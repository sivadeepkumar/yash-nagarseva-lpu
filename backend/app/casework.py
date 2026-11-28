"""Phase 3 casework: what staff (and a citizen reopening) can do to a complaint.

Every action:
  1. loads the complaint with a row lock and checks the `version` the user saw (optimistic lock -> 409),
  2. checks the user may see it (else 404) and may do this action (else 403),
  3. checks the status rules in workflow.py (else 409),
  4. changes columns, appends status_history (actor = staff username), refreshes the metadata JSON
     (validated against the schema), bumps `version`, and copies the new status to linked duplicates.
"""
import copy
import json
import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import jsonschema
from fastapi import HTTPException
from sqlalchemy import and_, func, or_, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import storage
from .config import settings
from .departments import (CATEGORIES, DEPARTMENTS, OPEN_STATUSES, TRIAGE, bump_severity, department_for,
                          real_departments)
from .image_utils import ImageError, hamming, is_too_blurry, is_too_dark, process_and_save
from .models import Citizen, Complaint, ComplaintImage, Notification, StaffUser, StatusHistory, TransferRequest
from .notify import tell_citizen, tell_worker
from .pipeline import SCHEMA, _haversine_m, find_reused_photo, parse_captures, photo_position
from .workflow import STATUS_TEXT, can_start, check_action, check_transition, now, reopen_allowed_until, sla_deadline

log = logging.getLogger("nagarseva.casework")
IST = ZoneInfo("Asia/Kolkata")
STALE_MSG = "This complaint was updated by someone else. Please reload and try again."


def _iso(dt: datetime | None) -> str | None:
    return dt.isoformat() if dt else None


# ---------------------------------------------------------------- permissions
def can_view(db: Session, u: StaffUser, c: Complaint) -> bool:
    if u.role == "CENTRAL_ADMIN":
        return True
    if u.role == "TRIAGE_OFFICER":
        return c.department == TRIAGE or _pending_transfer(db, c) is not None
    if u.role == "DEPT_ADMIN":
        return c.department == u.department
    if u.role == "FIELD_WORKER":
        return c.department == u.department and c.assigned_to == u.id
    return False


def _is_owner_admin(u: StaffUser, c: Complaint) -> bool:
    return u.role == "DEPT_ADMIN" and c.department == u.department


def _is_field_actor(u: StaffUser, c: Complaint) -> bool:
    return _is_owner_admin(u, c) or (u.role == "FIELD_WORKER" and c.department == u.department
                                     and c.assigned_to == u.id)


def _is_triage(u: StaffUser, c: Complaint) -> bool:
    return u.role == "TRIAGE_OFFICER" and c.department == TRIAGE


PERMISSION = {
    "mark_genuine": _is_owner_admin,
    "assign": _is_owner_admin,
    "reject": lambda u, c: _is_owner_admin(u, c) or _is_triage(u, c),
    "start": _is_field_actor,
    "resolve": _is_field_actor,
    "request_transfer": _is_owner_admin,
    "triage_assign": _is_triage,
    "link_duplicate": lambda u, c: _is_owner_admin(u, c) or _is_triage(u, c),
}


def allowed_actions(db: Session, u: StaffUser, c: Complaint) -> list[str]:
    if c.is_duplicate:
        return []
    out = [a for a, ok in PERMISSION.items() if ok(u, c) and can_start(a, c.status)]
    if "request_transfer" in out and _pending_transfer(db, c):
        out.remove("request_transfer")
    if "resolve" in out and c.assigned_to is None:
        out.remove("resolve")
    if "start" in out and c.assigned_to is None:
        out.remove("start")
    if "link_duplicate" in out and c.reporter_count > 1:
        out.remove("link_duplicate")  # it already has reports linked to it
    return out


def _require(action: str, db: Session, u: StaffUser, c: Complaint) -> None:
    if c.is_duplicate:
        raise HTTPException(409, f"This report is linked to {c.master_complaint_id}. Act on that complaint instead.")
    if not PERMISSION[action](u, c):
        raise HTTPException(403, "Your role can't do this on this complaint.")
    check_action(action, c.status)


# ---------------------------------------------------------------- loading
def get_for_staff(db: Session, u: StaffUser, complaint_id: str, version: int | None = None,
                  lock: bool = False) -> Complaint:
    q = select(Complaint).where(Complaint.complaint_id == complaint_id)
    if lock:
        q = q.with_for_update()
    c = db.scalar(q)
    if not c or not can_view(db, u, c):
        raise HTTPException(404, "Complaint not found.")
    if version is not None and c.version != version:
        raise HTTPException(409, STALE_MSG)
    return c


def _pending_transfer(db: Session, c: Complaint) -> TransferRequest | None:
    return db.scalar(select(TransferRequest).where(TransferRequest.complaint_pk == c.id,
                                                   TransferRequest.status == "PENDING"))


def _worker(db: Session, dept: str, worker: str | None) -> StaffUser:
    w = db.scalar(select(StaffUser).where(StaffUser.username == (worker or "").strip().lower()))
    if not w or not w.active or w.role != "FIELD_WORKER" or w.department != dept:
        raise HTTPException(400, "Choose a field worker from your department.")
    return w


def _text(value: str | None, what: str, min_len: int = 5) -> str:
    value = (value or "").strip()
    if len(value) < min_len:
        raise HTTPException(400, f"Please write a {what} (at least {min_len} characters).")
    return value[:1000]


# ---------------------------------------------------------------- shared helpers
def refresh_meta(c: Complaint, review: dict | None = None, routing: dict | None = None,
                 duplicate: dict | None = None, reset_review: bool = False) -> None:
    """Rebuild the parts of the metadata JSON that mirror columns, then validate and reassign."""
    m = copy.deepcopy(c.meta)
    m["status"] = c.status
    m["routing"] = {**m.get("routing", {}), "department": c.department, "routing_status": c.routing_status,
                    "category": c.category, **(routing or {})}
    m["classification"] = {**m.get("classification", {}), "severity": c.severity}
    m["duplicate"] = {**m.get("duplicate", {}), "is_duplicate": c.is_duplicate,
                      "master_complaint_id": c.master_complaint_id, "reporter_count": c.reporter_count,
                      **(duplicate or {})}
    m["sla"] = {"hours": settings.sla_hours.get(c.severity, 72), "started_at": _iso(c.routed_at),
                "deadline": _iso(c.sla_deadline)}
    if reset_review:
        m["review"] = None
    if review:
        m["review"] = {**(m.get("review") or {}), **review}
    jsonschema.validate(m, SCHEMA)
    c.meta = m  # reassign: SQLAlchemy does not see in-place JSONB changes


def _history(db: Session, c: Complaint, actor: str, note: str | None = None, citizen_note: str | None = None):
    db.add(StatusHistory(complaint_pk=c.id, status=c.status, actor=actor[:40], note=note, citizen_note=citizen_note))


def _set_status(db: Session, c: Complaint, new: str, actor: str, note: str | None = None,
                citizen_note: str | None = None) -> None:
    check_transition(c.status, new)
    c.status = new
    _history(db, c, actor, note, citizen_note)
    if citizen_note:
        tell_citizen(db.get(Citizen, c.citizen_id), c.complaint_id, new, citizen_note)


def _notify(db: Session, dept: str, c: Complaint, type_: str) -> None:
    db.add(Notification(department=dept, complaint_id=c.complaint_id, type=type_))


def _mark_read(db: Session, dept: str | None, complaint_id: str) -> None:
    q = update(Notification).where(Notification.complaint_id == complaint_id, Notification.read_at.is_(None))
    if dept:
        q = q.where(Notification.department == dept)
    db.execute(q.values(read_at=now()))


def _restart_sla(c: Complaint) -> None:
    c.routed_at = now()
    c.sla_deadline = sla_deadline(c.severity, c.routed_at)


def _sync_duplicates(db: Session, master: Complaint, citizen_note: str | None = None) -> None:
    """Linked duplicate reports follow their master: same status, same department, same resolution."""
    dups = db.scalars(select(Complaint).where(Complaint.master_complaint_id == master.complaint_id,
                                              Complaint.is_duplicate.is_(True)).with_for_update()).all()
    mreview = master.meta.get("review") or {}
    for d in dups:
        changed = d.status != master.status
        d.status, d.department, d.resolved_at = master.status, master.department, master.resolved_at
        d.version += 1
        if changed:
            _history(db, d, "system", f"follows master {master.complaint_id}", citizen_note)
            if citizen_note:
                tell_citizen(db.get(Citizen, d.citizen_id), d.complaint_id, d.status, citizen_note)
        follow = {"follows_master": master.complaint_id}
        for k in ("verdict", "reason", "resolution_note", "resolved_at", "after_image_id", "after_image_uri"):
            if k in mreview:
                follow[k] = mreview[k]
        refresh_meta(d, review=follow)


def _finish(db: Session, c: Complaint, citizen_note: str | None = None, **meta_kw) -> Complaint:
    c.version += 1
    refresh_meta(c, **meta_kw)
    _sync_duplicates(db, c, citizen_note)
    db.commit()
    db.refresh(c)
    return c


# ---------------------------------------------------------------- actions
def mark_genuine(db: Session, u: StaffUser, c: Complaint, worker: str | None, note: str | None) -> Complaint:
    _require("mark_genuine", db, u, c)
    w = _worker(db, c.department, worker) if worker else None
    if not w and c.status == "UNDER_REVIEW":
        raise HTTPException(409, "Already marked genuine. Choose a field worker to assign it.")
    review = {"reviewed_by": u.username, "reviewed_at": now().isoformat(), "verdict": "GENUINE",
              "reason": (note or "").strip()[:1000]}
    if w:
        c.assigned_to = w.id
        review["assigned_worker"] = w.username
        review["assigned_at"] = now().isoformat()
        cn = "Checked and accepted. A field worker has been assigned."
        _set_status(db, c, "ASSIGNED", u.username, f"genuine; assigned to {w.username}. {note or ''}".strip(), cn)
        tell_worker(w, c.complaint_id)
    else:
        cn = "Checked and accepted by the department."
        _set_status(db, c, "UNDER_REVIEW", u.username, f"genuine. {note or ''}".strip(), cn)
    return _finish(db, c, cn, review=review)


def assign(db: Session, u: StaffUser, c: Complaint, worker: str) -> Complaint:
    _require("assign", db, u, c)
    w = _worker(db, c.department, worker)
    previous = c.assigned_to
    c.assigned_to = w.id
    review = {"assigned_worker": w.username, "assigned_at": now().isoformat()}
    if c.status == "REOPENED" and not (c.meta.get("review") or {}).get("verdict"):
        review.update({"verdict": "GENUINE", "reviewed_by": u.username, "reviewed_at": now().isoformat()})
    if c.status in ("UNDER_REVIEW", "REOPENED"):
        cn = "A field worker has been assigned."
        _set_status(db, c, "ASSIGNED", u.username, f"assigned to {w.username}", cn)
    else:  # re-assign while ASSIGNED / IN_PROGRESS: status stays
        cn = None
        if previous == w.id:
            raise HTTPException(409, f"{w.display_name} is already assigned.")
        _set_status(db, c, c.status, u.username, f"re-assigned to {w.username}")
    tell_worker(w, c.complaint_id)
    return _finish(db, c, cn, review=review)


def reject(db: Session, u: StaffUser, c: Complaint, reason: str) -> Complaint:
    _require("reject", db, u, c)
    reason = _text(reason, "reason")
    cn = f"Not accepted: {reason}"
    _set_status(db, c, "REJECTED", u.username, f"not genuine: {reason}", cn)
    review = {"reviewed_by": u.username, "reviewed_at": now().isoformat(), "verdict": "NOT_GENUINE",
              "reason": reason}
    pending = _pending_transfer(db, c)
    if pending:
        pending.status, pending.decided_by, pending.decided_at = "DENIED", u.username, now()
        pending.decision_note = "complaint was rejected"
    return _finish(db, c, cn, review=review)


def start(db: Session, u: StaffUser, c: Complaint) -> Complaint:
    _require("start", db, u, c)
    if c.assigned_to is None:
        raise HTTPException(409, "Assign a field worker first.")
    cn = "Work has started on site."
    _set_status(db, c, "IN_PROGRESS", u.username, "work started", cn)
    return _finish(db, c, cn, review={"started_at": now().isoformat(), "started_by": u.username})


def resolve(db: Session, u: StaffUser, c: Complaint, photo: bytes | None, note: str,
            capture_info: str | None = None) -> Complaint:
    _require("resolve", db, u, c)
    if c.assigned_to is None:
        raise HTTPException(409, "Assign a field worker first.")
    note = _text(note, "resolution note")
    if not photo:
        raise HTTPException(400, "Upload an 'after' photo taken at the site.")
    try:
        saved = process_and_save(photo)
    except ImageError as e:
        raise HTTPException(400, str(e))
    try:
        reused = find_reused_photo(db, saved.phash, settings.after_photo_max_hamming)
        if reused:
            raise HTTPException(400, f"This photo was already used ({reused}). Upload a new photo taken after the fix.")
        flags = []
        own = db.scalars(select(ComplaintImage.phash).where(ComplaintImage.complaint_pk == c.id,
                                                            ComplaintImage.kind == "citizen")).all()
        if any(hamming(saved.phash, h) <= settings.reused_photo_max_hamming for h in own):
            flags.append("after photo looks very similar to the citizen's photo: check the fix is visible")
        if is_too_blurry(saved):
            flags.append("after photo looks blurry")
        if is_too_dark(saved):
            flags.append("after photo is very dark")
        db.add(ComplaintImage(image_id=saved.image_id, complaint_pk=c.id, path=saved.path, sha256=saved.sha256,
                              phash=saved.phash, width=saved.width, height=saved.height,
                              captured_at=saved.captured_at, exif_lat=saved.exif_lat, exif_lng=saved.exif_lng,
                              kind="after", uploaded_by=u.username))
        cap = parse_captures(capture_info, 1)[0]
        pos = photo_position(saved, cap)
        if pos:
            d = _haversine_m(c.latitude, c.longitude, pos[0], pos[1])
            if d > 500:
                flags.append(f"after photo GPS is {d:.0f} m from the complaint")
        if cap and cap["source"] != "camera":
            flags.append("after photo was picked from the gallery, not taken with the app camera")
        c.resolved_at = now()
        days = settings.reopen_window_days
        cn = f"Fixed: {note}. Not fixed? You can reopen within {days} days."
        _set_status(db, c, "RESOLVED", u.username, f"resolved: {note}", cn)
        return _finish(db, c, cn, review={
            "after_image_id": saved.image_id, "after_image_uri": saved.path, "resolution_note": note,
            "resolved_at": c.resolved_at.isoformat(), "resolved_by": u.username, "after_photo_notes": flags,
            "after_photo_capture": cap})
    except Exception:
        db.rollback()
        storage.delete(saved.path)
        raise


def request_transfer(db: Session, u: StaffUser, c: Complaint, to_department: str, reason: str) -> Complaint:
    _require("request_transfer", db, u, c)
    to = (to_department or "").upper()
    if to not in real_departments() or to == c.department:
        raise HTTPException(400, "Choose another department.")
    reason = _text(reason, "reason")
    if _pending_transfer(db, c):
        raise HTTPException(409, "A transfer request is already waiting for approval.")
    db.add(TransferRequest(complaint_pk=c.id, from_department=c.department, to_department=to, reason=reason,
                           status="PENDING", requested_by=u.username))
    _notify(db, TRIAGE, c, "transfer_request")
    _history(db, c, u.username, f"transfer to {to} requested: {reason}")
    try:
        return _finish(db, c)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A transfer request is already waiting for approval.")


def decide_transfer(db: Session, u: StaffUser, request_id: int, approve: bool, note: str | None) -> TransferRequest:
    if u.role not in ("TRIAGE_OFFICER", "CENTRAL_ADMIN"):
        raise HTTPException(403, "Only the triage desk or central admin can decide transfers.")
    tr = db.get(TransferRequest, request_id, with_for_update=True)
    if not tr:
        raise HTTPException(404, "Transfer request not found.")
    if tr.status != "PENDING":
        raise HTTPException(409, f"This request was already {tr.status.lower()}.")
    c = db.scalar(select(Complaint).where(Complaint.id == tr.complaint_pk).with_for_update())
    tr.decided_by, tr.decided_at, tr.decision_note = u.username, now(), (note or "").strip()[:1000] or None
    if approve:
        check_action("approve_transfer", c.status)
        if c.department != tr.from_department:
            raise HTTPException(409, STALE_MSG)
        tr.status = "APPROVED"
        _mark_read(db, c.department, c.complaint_id)
        c.department, c.routing_status, c.assigned_to = tr.to_department, "TRANSFERRED", None
        _restart_sla(c)
        cn = f"Moved to {DEPARTMENTS[tr.to_department]}."
        _set_status(db, c, "REGISTERED", u.username,
                    f"transfer {tr.from_department} -> {tr.to_department} approved", cn)
        _notify(db, tr.to_department, c, "transfer_in")
        _finish(db, c, cn, reset_review=True, routing={"transfer": {
            "from": tr.from_department, "to": tr.to_department, "reason": tr.reason,
            "requested_by": tr.requested_by, "approved_by": u.username, "approved_at": now().isoformat()}})
    else:
        tr.status = "DENIED"
        _history(db, c, u.username, f"transfer to {tr.to_department} denied: {note or ''}".strip())
        _notify(db, tr.from_department, c, "transfer_denied")
        _finish(db, c)
    _mark_read(db, TRIAGE, c.complaint_id)
    db.commit()
    return tr


def triage_assign(db: Session, u: StaffUser, c: Complaint, category: str, note: str | None) -> Complaint:
    _require("triage_assign", db, u, c)
    if category not in CATEGORIES or category == "unclear":
        raise HTTPException(400, "Choose the problem type.")
    dept = department_for(category)
    c.category, c.department, c.routing_status, c.assigned_to = category, dept, "MANUALLY_ASSIGNED", None
    _restart_sla(c)
    cn = f"Checked by an officer and sent to {DEPARTMENTS[dept]}."
    _set_status(db, c, "REGISTERED", u.username, f"triage: {category} -> {dept}. {note or ''}".strip(), cn)
    _mark_read(db, TRIAGE, c.complaint_id)
    _notify(db, dept, c, "triage_assigned")
    return _finish(db, c, cn, routing={"assigned_by": u.username, "assigned_at": now().isoformat(),
                                       "admin_notified": True, "admin_notified_at": now().isoformat()})


def link_duplicate(db: Session, u: StaffUser, c: Complaint, master_id: str) -> Complaint:
    _require("link_duplicate", db, u, c)
    if c.reporter_count > 1:
        raise HTTPException(409, "Other reports are already linked to this complaint.")
    master = db.scalar(select(Complaint).where(Complaint.complaint_id == master_id).with_for_update())
    if not master or master.id == c.id or master.is_duplicate or master.status not in OPEN_STATUSES:
        raise HTTPException(400, "Choose an open original complaint.")
    if u.role == "DEPT_ADMIN" and master.department != u.department:
        raise HTTPException(400, "The original must belong to your department.")
    dist = _haversine_m(c.latitude, c.longitude, master.latitude, master.longitude)
    _mark_read(db, None, c.complaint_id)
    c.is_duplicate, c.master_complaint_id, c.routing_status = True, master.complaint_id, "LINKED_DUPLICATE"
    c.category, c.department, c.assigned_to = master.category, master.department, None
    c.status = master.status  # follows the master from now on (not a normal transition)
    cn = f"Already reported as {master.complaint_id}. We linked your report to it."
    _history(db, c, u.username, f"linked as duplicate of {master.complaint_id} ({dist:.0f} m)", cn)
    tell_citizen(db.get(Citizen, c.citizen_id), c.complaint_id, c.status, cn)

    master.reporter_count += 1
    if master.reporter_count in (3, 6):
        master.severity = bump_severity(master.severity)
        master.sla_deadline = sla_deadline(master.severity, master.routed_at or master.created_at)
    _history(db, master, u.username, f"linked duplicate {c.complaint_id}; reporters now {master.reporter_count}")
    master.version += 1
    refresh_meta(master)
    c.version += 1
    refresh_meta(c, duplicate={"distance_m": round(dist, 1), "linked_by": u.username,
                               "same_citizen": master.citizen_id == c.citizen_id})
    db.commit()
    db.refresh(c)
    return c


def reopen(db: Session, citizen: Citizen, complaint_id: str, reason: str) -> Complaint:
    own = db.scalar(select(Complaint).where(Complaint.complaint_id == complaint_id))
    if not own or own.citizen_id != citizen.id:
        raise HTTPException(404, "Complaint not found.")
    target_id = own.master_complaint_id if own.is_duplicate else own.complaint_id
    c = db.scalar(select(Complaint).where(Complaint.complaint_id == target_id).with_for_update())
    check_action("reopen", c.status)
    until = reopen_allowed_until(c.resolved_at)
    if not until or now() > until:
        raise HTTPException(409, f"Complaints can be reopened only within {settings.reopen_window_days} days of the fix.")
    reason = _text(reason, "reason")
    c.severity = bump_severity(c.severity)
    c.reopen_count += 1
    c.resolved_at = None
    _restart_sla(c)
    cn = "Reopened. The department has been told the problem is not fixed."
    _set_status(db, c, "REOPENED", citizen.citizen_ref, f"reopened by citizen: {reason}", cn)
    _notify(db, c.department, c, "reopened")
    return _finish(db, c, cn, review={"reopened_at": now().isoformat(), "reopen_reason": reason,
                                      "reopened_by": citizen.citizen_ref, "reopen_count": c.reopen_count})


def auto_close(db: Session) -> int:
    """Close RESOLVED complaints whose reopen window has passed. Returns how many were closed."""
    cutoff = now() - timedelta(days=settings.reopen_window_days)
    rows = db.scalars(select(Complaint).where(Complaint.status == "RESOLVED", Complaint.is_duplicate.is_(False),
                                              Complaint.resolved_at < cutoff).with_for_update(skip_locked=True)).all()
    for c in rows:
        _set_status(db, c, "CLOSED", "system", "reopen window passed", "Closed.")
        c.version += 1
        refresh_meta(c)
        _sync_duplicates(db, c, "Closed.")
    db.commit()
    return len(rows)


# ---------------------------------------------------------------- views
def _scope(u: StaffUser):
    if u.role == "CENTRAL_ADMIN":
        return True
    if u.role == "TRIAGE_OFFICER":
        return Complaint.department == TRIAGE
    if u.role == "DEPT_ADMIN":
        return Complaint.department == u.department
    return and_(Complaint.department == u.department, Complaint.assigned_to == u.id)


def _overdue_clause():
    return and_(Complaint.status.in_(OPEN_STATUSES), Complaint.sla_deadline < func.now())


TABS = {
    "new": lambda: Complaint.status.in_(("REGISTERED", "REOPENED")),
    "review": lambda: Complaint.status == "UNDER_REVIEW",
    "assigned": lambda: Complaint.status == "ASSIGNED",
    "in_progress": lambda: Complaint.status == "IN_PROGRESS",
    "resolved": lambda: Complaint.status.in_(("RESOLVED", "CLOSED")),
    "rejected": lambda: Complaint.status == "REJECTED",
    "overdue": _overdue_clause,
    "open": lambda: Complaint.status.in_(OPEN_STATUSES),
    "all": lambda: True,
}


def _names(db: Session, ids) -> dict[int, StaffUser]:
    ids = {i for i in ids if i}
    if not ids:
        return {}
    return {s.id: s for s in db.scalars(select(StaffUser).where(StaffUser.id.in_(ids)))}


def list_item(c: Complaint, workers: dict[int, StaffUser]) -> dict:
    m = c.meta
    w = workers.get(c.assigned_to)
    return {
        "complaint_id": c.complaint_id, "category": c.category,
        "category_label": CATEGORIES.get(c.category, (None, c.category))[1],
        "confidence": c.confidence, "ward": c.ward, "severity": c.severity, "reporter_count": c.reporter_count,
        "status": c.status, "department": c.department, "created_at": _iso(c.created_at),
        "sla_deadline": _iso(c.sla_deadline), "overdue": bool(c.status in OPEN_STATUSES and c.sla_deadline
                                                              and c.sla_deadline < now()),
        "assigned_to": w.display_name if w else None, "ai_summary": m.get("complaint", {}).get("ai_summary"),
        "legitimacy": m.get("ai_flags", {}).get("legitimacy_level"), "is_duplicate": c.is_duplicate,
        "master_complaint_id": c.master_complaint_id, "routing_status": c.routing_status,
        "latitude": c.latitude, "longitude": c.longitude, "version": c.version,
    }


def list_complaints(db: Session, u: StaffUser, tab: str = "new", limit: int = 300) -> list[dict]:
    if tab == "duplicates":
        q = select(Complaint).where(_scope(u), Complaint.is_duplicate.is_(True))
    else:
        if tab not in TABS:
            raise HTTPException(400, "Unknown tab.")
        q = select(Complaint).where(_scope(u), TABS[tab](), Complaint.is_duplicate.is_(False))
    order = [Complaint.sla_deadline.asc().nulls_last()] if tab not in ("resolved", "rejected", "duplicates") \
        else [Complaint.updated_at.desc()]
    rows = db.scalars(q.order_by(*order).limit(limit)).all()
    workers = _names(db, [c.assigned_to for c in rows])
    return [list_item(c, workers) for c in rows]


def kpis(db: Session, u: StaffUser) -> dict:
    base = and_(_scope(u), Complaint.is_duplicate.is_(False))
    start_today = datetime.now(IST).replace(hour=0, minute=0, second=0, microsecond=0)

    def count(*cond):
        return db.scalar(select(func.count()).select_from(Complaint).where(base, *cond))
    return {
        "new": count(Complaint.status.in_(("REGISTERED", "REOPENED"))),
        "overdue": count(_overdue_clause()),
        "in_progress": count(Complaint.status.in_(("ASSIGNED", "IN_PROGRESS"))),
        "resolved_today": count(Complaint.resolved_at >= start_today),
    }


def nearby_open(db: Session, c: Complaint, radius_m: float | None = None) -> list[dict]:
    """Open original complaints near this one (any category), for spotting duplicates by eye."""
    radius_m = radius_m or max(settings.duplicate_radius_m * 3, 300)
    rows = db.execute(text("""
        SELECT complaint_id, category, department, status, ST_Distance(location, ST_GeogFromText(:p)) AS d
        FROM complaints
        WHERE id <> :id AND is_duplicate = false AND status = ANY(:open)
          AND ST_DWithin(location, ST_GeogFromText(:p), :r)
        ORDER BY d LIMIT 10
    """), {"p": f"SRID=4326;POINT({c.longitude} {c.latitude})", "id": c.id, "open": list(OPEN_STATUSES),
           "r": radius_m}).all()
    return [{"complaint_id": r[0], "category": r[1], "category_label": CATEGORIES.get(r[1], (None, r[1]))[1],
             "department": r[2], "status": r[3], "distance_m": round(float(r[4]), 1),
             "same_category": r[1] == c.category} for r in rows]


def staff_detail(db: Session, u: StaffUser, c: Complaint) -> dict:
    m = json.loads(json.dumps(c.meta))
    m.get("citizen", {}).pop("aadhaar_vault_token", None)  # staff only ever see "Verified"
    workers = _names(db, [c.assigned_to])
    hist = db.scalars(select(StatusHistory).where(StatusHistory.complaint_pk == c.id)
                      .order_by(StatusHistory.at, StatusHistory.id)).all()
    imgs = db.scalars(select(ComplaintImage).where(ComplaintImage.complaint_pk == c.id)
                      .order_by(ComplaintImage.id)).all()
    transfers = db.scalars(select(TransferRequest).where(TransferRequest.complaint_pk == c.id)
                           .order_by(TransferRequest.created_at.desc())).all()
    linked = db.scalars(select(Complaint).where(Complaint.master_complaint_id == c.complaint_id,
                                                Complaint.is_duplicate.is_(True))).all()
    return {
        **list_item(c, workers),
        "metadata": m,
        "description": c.description,
        "landmark": m.get("location", {}).get("landmark"),
        "images": [{"image_id": i.image_id, "kind": i.kind, "uploaded_by": i.uploaded_by} for i in imgs],
        "history": [{"status": h.status, "note": h.note, "citizen_note": h.citizen_note, "actor": h.actor,
                     "at": _iso(h.at)} for h in hist],
        "transfers": [{"id": t.id, "from": t.from_department, "to": t.to_department, "reason": t.reason,
                       "status": t.status, "requested_by": t.requested_by, "decided_by": t.decided_by,
                       "decision_note": t.decision_note, "created_at": _iso(t.created_at)} for t in transfers],
        "linked_reports": [{"complaint_id": d.complaint_id, "created_at": _iso(d.created_at),
                            "description": d.description[:200]} for d in linked],
        "nearby_open": nearby_open(db, c) if not c.is_duplicate else [],
        "allowed_actions": allowed_actions(db, u, c),
        "workers": [{"username": w.username, "display_name": w.display_name}
                    for w in db.scalars(select(StaffUser).where(StaffUser.role == "FIELD_WORKER",
                                                                StaffUser.active.is_(True),
                                                                StaffUser.department == c.department)
                                        .order_by(StaffUser.display_name))] if _is_owner_admin(u, c) else [],
    }


def open_for_staff(db: Session, u: StaffUser, c: Complaint) -> None:
    """Opening a complaint marks this desk's notifications for it as read."""
    if u.role in ("DEPT_ADMIN", "TRIAGE_OFFICER"):
        _mark_read(db, u.department, c.complaint_id)
        db.commit()


def citizen_timeline(db: Session, c: Complaint) -> dict:
    """Extra fields for the citizen's 'My complaints' page."""
    target = c
    if c.is_duplicate and c.master_complaint_id:
        target = db.scalar(select(Complaint).where(Complaint.complaint_id == c.master_complaint_id)) or c
    hist = db.scalars(select(StatusHistory).where(StatusHistory.complaint_pk == c.id,
                                                  StatusHistory.citizen_note.is_not(None))
                      .order_by(StatusHistory.at, StatusHistory.id)).all()
    after = db.scalars(select(ComplaintImage).where(ComplaintImage.complaint_pk == target.id,
                                                    ComplaintImage.kind == "after")).all()
    review = (target.meta.get("review") or {})
    until = reopen_allowed_until(target.resolved_at) if target.status == "RESOLVED" else None
    return {
        "timeline": [{"status": h.status, "label": STATUS_TEXT.get(h.status, h.status), "note": h.citizen_note,
                      "at": _iso(h.at)} for h in hist],
        "rejection_reason": review.get("reason") if target.status == "REJECTED" else None,
        "resolution_note": review.get("resolution_note") if target.status in ("RESOLVED", "CLOSED") else None,
        "after_images": [{"image_id": i.image_id, "complaint_id": target.complaint_id} for i in after],
        "can_reopen": bool(until and now() <= until),
        "reopen_until": _iso(until),
        "sla_deadline": _iso(target.sla_deadline),
    }


def citizen_can_see_image(db: Session, citizen: Citizen, img: ComplaintImage) -> bool:
    owner = img.complaint
    if owner.citizen_id == citizen.id:
        return True
    if img.kind != "after":
        return False
    return db.scalar(select(func.count()).select_from(Complaint).where(
        Complaint.citizen_id == citizen.id, Complaint.master_complaint_id == owner.complaint_id)) > 0


# ---------------------------------------------------------------- central dashboard
def central_summary(db: Session) -> dict:
    nd = Complaint.is_duplicate.is_(False)

    def count(*cond):
        return db.scalar(select(func.count()).select_from(Complaint).where(nd, *cond))
    resolved_ever = count(or_(Complaint.status.in_(("RESOLVED", "CLOSED")), Complaint.reopen_count > 0))
    reopened = count(Complaint.reopen_count > 0)
    fix_h = func.extract("epoch", Complaint.resolved_at - Complaint.created_at) / 3600.0
    avg_fix = db.scalar(select(func.avg(fix_h)).where(nd, Complaint.resolved_at.is_not(None)))

    per_dept = []
    for d, name in DEPARTMENTS.items():
        per_dept.append({
            "department": d, "name": name,
            "open": count(Complaint.department == d, Complaint.status.in_(OPEN_STATUSES)),
            "overdue": count(Complaint.department == d, _overdue_clause()),
            "resolved": count(Complaint.department == d, Complaint.status.in_(("RESOLVED", "CLOSED"))),
            "avg_fix_hours": _round(db.scalar(select(func.avg(fix_h)).where(
                nd, Complaint.department == d, Complaint.resolved_at.is_not(None)))),
        })
    cats = db.execute(select(Complaint.category, func.count()).where(nd).group_by(Complaint.category)
                      .order_by(func.count().desc())).all()
    # Hotspots: open complaints grouped into ~330 m grid cells
    cells = db.execute(text("""
        SELECT round(latitude::numeric / 0.003) AS gy, round(longitude::numeric / 0.003) AS gx,
               count(*) AS n, avg(latitude) AS lat, avg(longitude) AS lng,
               mode() WITHIN GROUP (ORDER BY category) AS top_category,
               sum(reporter_count) AS reporters
        FROM complaints WHERE is_duplicate = false AND status = ANY(:open)
        GROUP BY gy, gx ORDER BY n DESC, reporters DESC LIMIT 200
    """), {"open": list(OPEN_STATUSES)}).all()
    pending = db.scalars(select(TransferRequest).where(TransferRequest.status == "PENDING")
                         .order_by(TransferRequest.created_at)).all()
    pend_c = {c.id: c for c in db.scalars(select(Complaint).where(
        Complaint.id.in_([t.complaint_pk for t in pending])))} if pending else {}
    return {
        "totals": {
            "complaints": count(), "open": count(Complaint.status.in_(OPEN_STATUSES)),
            "overdue": count(_overdue_clause()), "resolved": count(Complaint.status.in_(("RESOLVED", "CLOSED"))),
            "rejected": count(Complaint.status == "REJECTED"),
            "duplicates_linked": db.scalar(select(func.count()).select_from(Complaint)
                                           .where(Complaint.is_duplicate.is_(True))),
            "needs_triage": count(Complaint.department == TRIAGE, Complaint.status.in_(OPEN_STATUSES)),
            "reopen_rate": round(reopened / resolved_ever, 3) if resolved_ever else None,
            "avg_fix_hours": _round(avg_fix),
        },
        "departments": per_dept,
        "categories": [{"category": c, "label": CATEGORIES.get(c, (None, c))[1], "count": n} for c, n in cats],
        "hotspots": [{"lat": float(r.lat), "lng": float(r.lng), "count": int(r.n), "reporters": int(r.reporters),
                      "top_category": r.top_category,
                      "top_category_label": CATEGORIES.get(r.top_category, (None, r.top_category))[1]}
                     for r in cells],
        "pending_transfers": [transfer_view(t, pend_c.get(t.complaint_pk)) for t in pending],
    }


def transfer_view(t: TransferRequest, c: Complaint | None) -> dict:
    return {"id": t.id, "complaint_id": c.complaint_id if c else None, "from": t.from_department,
            "from_name": DEPARTMENTS.get(t.from_department), "to": t.to_department,
            "to_name": DEPARTMENTS.get(t.to_department), "reason": t.reason, "requested_by": t.requested_by,
            "created_at": _iso(t.created_at), "status": t.status,
            "category_label": CATEGORIES.get(c.category, (None, c.category))[1] if c else None,
            "complaint_status": c.status if c else None}


def _round(v) -> float | None:
    return round(float(v), 1) if v is not None else None
