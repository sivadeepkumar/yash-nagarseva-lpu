"""Phase 2 pipeline: one submitted complaint -> verified, classified, de-duplicated, routed metadata."""
import json
import logging
import math
from datetime import datetime, timezone
from pathlib import Path

import jsonschema
from fastapi import HTTPException
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from . import ai, storage
from .config import settings
from .departments import DEPARTMENTS, OPEN_STATUSES, SEVERITIES, bump_severity, department_for
from .image_utils import ImageError, SavedImage, hamming, is_too_blurry, is_too_dark, process_and_save
from .models import Citizen, Complaint, ComplaintImage, Notification, StatusHistory
from .notify import tell_citizen
from .workflow import sla_deadline

log = logging.getLogger("nagarseva.pipeline")
SCHEMA = json.loads((Path(__file__).parent / "schema" / "complaint_metadata.schema.json").read_text())


def _haversine_m(lat1, lng1, lat2, lng2) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _point(lat: float, lng: float) -> str:
    return f"SRID=4326;POINT({lng} {lat})"


def find_ward(db: Session, lat: float, lng: float) -> str | None:
    row = db.execute(text(
        "SELECT ward_code FROM wards WHERE ST_Covers(geom, ST_GeogFromText(:p)) LIMIT 1"
    ), {"p": _point(lat, lng)}).first()
    return row[0] if row else None


def find_duplicate_master(db: Session, category: str, lat: float, lng: float) -> tuple[Complaint, float] | None:
    """Duplicate rule: same category AND within DUPLICATE_RADIUS_M AND original still open."""
    row = db.execute(text("""
        SELECT id, ST_Distance(location, ST_GeogFromText(:p)) AS d
        FROM complaints
        WHERE category = :cat
          AND is_duplicate = false
          AND status = ANY(:open)
          AND ST_DWithin(location, ST_GeogFromText(:p), :r)
        ORDER BY d ASC
        LIMIT 1
    """), {"p": _point(lat, lng), "cat": category, "open": list(OPEN_STATUSES),
           "r": settings.duplicate_radius_m}).first()
    if not row:
        return None
    return db.get(Complaint, row[0], with_for_update=True), float(row[1])  # lock: reporter_count +1


def find_reused_photo(db: Session, phash: str, max_hamming: int | None = None) -> str | None:
    """Return the complaint_id that already has a visually identical photo (perceptual hash)."""
    limit = settings.reused_photo_max_hamming if max_hamming is None else max_hamming
    rows = db.execute(text(
        "SELECT ci.phash, c.complaint_id FROM complaint_images ci JOIN complaints c ON c.id = ci.complaint_pk"
    )).all()
    for other_hash, cid in rows:
        if hamming(phash, other_hash) <= limit:
            return cid
    return None


def _next_complaint_id(db: Session) -> str:
    n = db.execute(text("SELECT nextval('complaint_seq')")).scalar_one()
    now = datetime.now(timezone.utc)
    return f"GRV-{now:%Y}-{now:%m}-{n:06d}"


def _iso(dt: datetime | None) -> str | None:
    return dt.isoformat() if dt else None


def parse_captures(raw: str | None, count: int) -> list[dict | None]:
    """Capture info sent by the mobile app, one entry per photo (JSON list).

    [{"source": "camera"|"gallery", "latitude": .., "longitude": .., "accuracy_m": .., "taken_at": "ISO time"}]
    These values are reported by the app (not proven), so they only feed checks and notes, never decisions.
    """
    out: list[dict | None] = [None] * count
    if not raw:
        return out
    try:
        items = json.loads(raw)
    except ValueError:
        raise HTTPException(400, "capture_info must be a JSON list.")
    if not isinstance(items, list):
        raise HTTPException(400, "capture_info must be a JSON list.")
    for i, it in enumerate(items[:count]):
        if not isinstance(it, dict):
            continue
        cap = {"source": "camera" if it.get("source") == "camera" else "gallery"}
        try:
            la, lo = float(it["latitude"]), float(it["longitude"])
            if -90 <= la <= 90 and -180 <= lo <= 180:
                cap["latitude"], cap["longitude"] = round(la, 7), round(lo, 7)
        except (KeyError, TypeError, ValueError):
            pass
        try:
            cap["accuracy_m"] = round(max(0.0, float(it["accuracy_m"])), 1)
        except (KeyError, TypeError, ValueError):
            pass
        try:
            cap["taken_at"] = datetime.fromisoformat(str(it["taken_at"]).replace("Z", "+00:00")).isoformat()
        except (KeyError, ValueError):
            pass
        out[i] = cap
    return out


def photo_position(s: SavedImage, cap: dict | None) -> tuple[float, float, str] | None:
    """Where the photo was taken: EXIF GPS first, else the position the app reported at capture."""
    if s.exif_lat is not None and s.exif_lng is not None:
        return s.exif_lat, s.exif_lng, "exif"
    if cap and "latitude" in cap:
        return cap["latitude"], cap["longitude"], "app"
    return None


def submit_complaint(
    db: Session, citizen: Citizen, description: str, latitude: float, longitude: float,
    accuracy_m: float | None, landmark: str | None, files: list[bytes], capture_info: str | None = None,
) -> Complaint:
    description = (description or "").strip()
    if len(description) < 5:
        raise HTTPException(400, "Please describe the problem in a few words.")
    if len(description) > 2000:
        raise HTTPException(400, "Description is too long (max 2000 characters).")
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise HTTPException(400, "Location is not valid.")
    if not files:
        raise HTTPException(400, "Please add at least one photo.")
    if len(files) > settings.max_images:
        raise HTTPException(400, f"Maximum {settings.max_images} photos.")

    # 1) Save photos to images/ and run basic checks
    saved: list[SavedImage] = []
    try:
        for data in files:
            saved.append(process_and_save(data))
    except ImageError as e:
        for s in saved:
            storage.delete(s.path)
        raise HTTPException(400, str(e))

    try:
        captures = parse_captures(capture_info, len(saved))
        return _process(db, citizen, description, latitude, longitude, accuracy_m, landmark, saved, captures)
    except Exception:
        db.rollback()
        for s in saved:
            storage.delete(s.path)
        raise


def _process(db, citizen, description, lat, lng, accuracy_m, landmark, saved: list[SavedImage],
             captures: list[dict | None] | None = None) -> Complaint:
    captures = captures or [None] * len(saved)
    notes: list[str] = []

    # 2) Photo legitimacy signals that don't need AI
    reused_from = None
    for s in saved:
        reused_from = reused_from or find_reused_photo(db, s.phash)
    too_blurry = all(is_too_blurry(s) for s in saved)
    too_dark = all(is_too_dark(s) for s in saved)
    gps_dist = None
    for s, cap in zip(saved, captures):
        pos = photo_position(s, cap)
        if pos:
            gps_dist = round(_haversine_m(lat, lng, pos[0], pos[1]), 1)
            break
    in_app_camera = all(cap and cap["source"] == "camera" for cap in captures)
    if reused_from:
        notes.append(f"photo already used in {reused_from}")
    if too_blurry:
        notes.append("photo looks blurry")
    if too_dark:
        notes.append("photo is very dark")
    if gps_dist is not None and gps_dist > 500:
        notes.append(f"photo GPS is {gps_dist:.0f} m from the pin")

    # 3) AI: read photo + text
    result = ai.analyze(description, [s.ai_data_url for s in saved])
    category = result["category"]
    severity = result["severity"]
    if result.get("danger_signals") and SEVERITIES.index(severity) < SEVERITIES.index("HIGH"):
        severity = "HIGH"
    screenshot = result.get("looks_like_screenshot")
    if screenshot is None and any(s.looks_like_screenshot_hint for s in saved):
        screenshot = True
    elif any(s.looks_like_screenshot_hint for s in saved) and not screenshot:
        notes.append("image size/format typical of a screenshot")

    # 4) Legitimacy level (AI never rejects; RED just means a human must look closely)
    if reused_from or result.get("is_civic_issue") is False and result["ai_source"] == "groq":
        legitimacy = "RED"
    elif (screenshot or too_blurry or too_dark or result.get("photo_matches_text") is False
          or (gps_dist is not None and gps_dist > 500) or result["ai_source"] != "groq"):
        legitimacy = "AMBER"
    else:
        legitimacy = "GREEN"

    # 5) Location -> ward
    ward = find_ward(db, lat, lng)

    # 6) Duplicate check (same category within 100 m, original still open)
    dup = find_duplicate_master(db, category, lat, lng) if category != "unclear" else None

    recommended = department_for(category)
    complaint_id = _next_complaint_id(db)

    if dup:
        master, dist = dup
        routing_status, route_dept = "LINKED_DUPLICATE", master.department
        reason = f"same category within {settings.duplicate_radius_m:g} m of open complaint {master.complaint_id} ({dist:.0f} m)"
    elif (result["ai_source"] != "groq" or category == "unclear" or legitimacy == "RED"
          or result["confidence"] < settings.auto_assign_min_confidence
          or result.get("photo_matches_text") is False):
        routing_status, route_dept = "NEEDS_TRIAGE", "TRIAGE"
        why = []
        if result["ai_source"] != "groq":
            why.append("AI unavailable")
        if category == "unclear":
            why.append("category unclear")
        if result["confidence"] < settings.auto_assign_min_confidence:
            why.append(f"confidence {result['confidence']:.2f} < {settings.auto_assign_min_confidence:.2f}")
        if result.get("photo_matches_text") is False:
            why.append("photo does not match text")
        if legitimacy == "RED":
            why.append("photo legitimacy RED")
        reason = "; ".join(why)
    else:
        routing_status, route_dept = "AUTO_ASSIGNED", recommended
        reason = f"photo + text agree; confidence {result['confidence']:.2f} >= {settings.auto_assign_min_confidence:.2f}"

    # A duplicate follows its master's status (and department) from the start.
    status = dup[0].status if dup else "REGISTERED"
    routed_at = datetime.now(timezone.utc)
    c = Complaint(
        complaint_id=complaint_id, citizen_id=citizen.id, description=description,
        category=category, department=route_dept, severity=severity, confidence=result["confidence"],
        latitude=lat, longitude=lng, location=_point(lat, lng), ward=ward,
        status=status, routing_status=routing_status,
        is_duplicate=bool(dup), master_complaint_id=dup[0].complaint_id if dup else None,
        reporter_count=1, meta={}, version=1, routed_at=routed_at,
        sla_deadline=None if dup else sla_deadline(severity, routed_at), reopen_count=0,
    )
    db.add(c)
    db.flush()
    for s in saved:
        db.add(ComplaintImage(
            image_id=s.image_id, complaint_pk=c.id, path=s.path, sha256=s.sha256, phash=s.phash,
            width=s.width, height=s.height, captured_at=s.captured_at, exif_lat=s.exif_lat, exif_lng=s.exif_lng,
        ))
    if dup:
        citizen_note = f"Already reported nearby as {dup[0].complaint_id}. Your report is linked to it."
    elif routing_status == "NEEDS_TRIAGE":
        citizen_note = "Complaint registered. An officer will check it and send it to the right department."
    else:
        citizen_note = f"Complaint registered and sent to {DEPARTMENTS[route_dept]}."
    db.add(StatusHistory(complaint_pk=c.id, status=status, actor=citizen.citizen_ref, note=reason,
                         citizen_note=citizen_note))

    admin_notified = False
    if dup:
        master = dup[0]
        master.reporter_count += 1
        if master.reporter_count in (3, 6):  # more people affected -> raise severity, tighter SLA
            master.severity = bump_severity(master.severity)
            master.sla_deadline = sla_deadline(master.severity, master.routed_at or master.created_at)
        master.version += 1
        m = dict(master.meta)
        m["duplicate"] = {**m.get("duplicate", {}), "reporter_count": master.reporter_count}
        m["classification"] = {**m.get("classification", {}), "severity": master.severity}
        m["sla"] = {**m.get("sla", {}), "hours": settings.sla_hours.get(master.severity, 72),
                    "deadline": _iso(master.sla_deadline)}
        jsonschema.validate(m, SCHEMA)
        master.meta = m
        db.add(StatusHistory(complaint_pk=master.id, status=master.status, actor="system",
                             note=f"linked duplicate {complaint_id}; reporters now {master.reporter_count}"))
    else:
        db.add(Notification(department=route_dept, complaint_id=complaint_id, type="new_complaint"))
        admin_notified = True

    meta = {
        "complaint_id": complaint_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "citizen": {
            "citizen_ref": citizen.citizen_ref,
            "mobile_masked": citizen.mobile_masked,
            "mobile_otp_verified": citizen.mobile_otp_verified,
            "aadhaar_verified": citizen.aadhaar_verified,
            "aadhaar_vault_token": citizen.aadhaar_vault_token,
            "sign_in_method": citizen.sign_in_method,
            "email_masked": citizen.email_masked,
            "google_verified": citizen.google_verified,
        },
        "complaint": {
            "description": description,
            "language": result.get("language", "unknown"),
            "ai_summary": result.get("ai_summary", ""),
        },
        "classification": {
            "category": category,
            "department": recommended,
            "department_name": DEPARTMENTS[recommended],
            "severity": severity,
            "severity_reason": result.get("severity_reason", ""),
            "confidence": result["confidence"],
            "danger_signals": result.get("danger_signals", []),
            "visible_objects": result.get("visible_objects", []),
            "ai_source": result["ai_source"],
            "model": result.get("model"),
        },
        "location": {
            "latitude": lat, "longitude": lng, "accuracy_m": accuracy_m,
            "ward": ward, "landmark": landmark,
        },
        "images": [{
            "image_id": s.image_id, "image_uri": s.path, "captured_at": _iso(s.captured_at),
            "perceptual_hash": s.phash, "sha256": s.sha256, "width": s.width, "height": s.height,
            "exif_gps": {"latitude": s.exif_lat, "longitude": s.exif_lng} if s.exif_lat is not None else None,
            "app_capture": cap,
        } for s, cap in zip(saved, captures)],
        "ai_flags": {
            "is_civic_issue": bool(result.get("is_civic_issue")),
            "reused_photo": bool(reused_from),
            "looks_like_screenshot": screenshot,
            "photo_matches_text": result.get("photo_matches_text"),
            "too_blurry": too_blurry,
            "too_dark": too_dark,
            "exif_gps_distance_m": gps_dist,
            "in_app_camera": in_app_camera,
            "legitimacy_level": legitimacy,
            "notes": notes,
        },
        "duplicate": {
            "is_duplicate": bool(dup),
            "rule": f"same category within {settings.duplicate_radius_m:g} m, original still open",
            "master_complaint_id": dup[0].complaint_id if dup else None,
            "distance_m": round(dup[1], 1) if dup else None,
            "reporter_count": 1,
            "same_citizen": bool(dup and dup[0].citizen_id == citizen.id),
        },
        "routing": {
            "recommended_department": recommended,
            "department": route_dept,
            "routing_status": routing_status,
            "routing_reason": reason,
            "category": category,
            "admin_notified": admin_notified,
            "admin_notified_at": datetime.now(timezone.utc).isoformat() if admin_notified else None,
        },
        "sla": {
            "hours": None if dup else settings.sla_hours.get(severity, 72),
            "started_at": None if dup else _iso(routed_at),
            "deadline": _iso(c.sla_deadline),
        },
        "status": status,
        "review": None,
    }
    jsonschema.validate(meta, SCHEMA)
    c.meta = meta
    tell_citizen(citizen, complaint_id, status, citizen_note)  # SMS log now; push after the commit
    db.commit()
    db.refresh(c)
    log.info("complaint %s -> %s (%s)", complaint_id, route_dept, routing_status)
    return c


def citizen_view(c: Complaint) -> dict:
    """Metadata safe to show the citizen (no vault token)."""
    m = json.loads(json.dumps(c.meta))
    m.get("citizen", {}).pop("aadhaar_vault_token", None)
    review = m.get("review")
    if review:  # citizens see the outcome, not staff usernames or internal storage paths
        keep = ["verdict", "resolution_note", "resolved_at", "reopened_at", "reopen_reason", "follows_master"]
        if review.get("verdict") == "NOT_GENUINE":
            keep.append("reason")
        m["review"] = {k: review[k] for k in keep if k in review}
    m["status"] = c.status
    m["current_department"] = c.department
    m["current_department_name"] = DEPARTMENTS.get(c.department, c.department)
    return m
