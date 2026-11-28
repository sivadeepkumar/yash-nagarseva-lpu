"""Phase 3 staff API: department admins, field workers, triage desk, central admin.

Login sets an httpOnly cookie. Every write needs the header `X-Requested-With: nagarseva` and the
complaint `version` the user is looking at (409 if someone else changed it first).
"""
from fastapi import APIRouter, Cookie, Depends, File, Form, Header, HTTPException, Response, UploadFile
from fastapi.responses import Response as RawResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import casework, devices, staff_auth, storage
from ..devices import DeviceBody
from ..notify import push_ready
from ..config import settings
from ..db import get_db
from ..departments import CATEGORIES, DEPARTMENTS, real_departments
from ..models import Complaint, ComplaintImage, Notification, StaffUser, TransferRequest
from ..staff_auth import current_staff, require

router = APIRouter(prefix="/api/staff", tags=["staff"])


class LoginBody(BaseModel):
    username: str
    password: str


class Versioned(BaseModel):
    version: int


class GenuineBody(Versioned):
    worker: str | None = None
    note: str | None = None


class AssignBody(Versioned):
    worker: str


class ReasonBody(Versioned):
    reason: str = Field(default="")


class TransferBody(Versioned):
    to_department: str
    reason: str = Field(default="")


class TriageBody(Versioned):
    category: str
    note: str | None = None


class LinkBody(Versioned):
    master_complaint_id: str


class DecideBody(BaseModel):
    note: str | None = None


# ---------------------------------------------------------------- session
@router.post("/login")
def login(body: LoginBody, response: Response, db: Session = Depends(get_db)):
    u, _ = staff_auth.login(db, body.username, body.password, response)
    return staff_auth.staff_view(u)


@router.post("/token-login")
def token_login(body: LoginBody, db: Session = Depends(get_db)):
    """Mobile app login: returns a bearer token instead of setting a cookie. Field workers only."""
    u, token = staff_auth.login(db, body.username, body.password, None)
    if u.role != "FIELD_WORKER":
        staff_auth.logout(db, token, None)
        raise HTTPException(403, "The app is for field workers. Please use the web portal.")
    return {"token": token, **staff_auth.staff_view(u)}


@router.post("/logout")
def logout(response: Response, ns_staff: str | None = Cookie(default=None),
           authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    bearer = (authorization or "").removeprefix("Bearer ").strip() or None
    staff_auth.logout(db, bearer or ns_staff, response)
    return {"ok": True}


@router.post("/devices")
def register_device(body: DeviceBody, u: StaffUser = Depends(current_staff), db: Session = Depends(get_db)):
    devices.register(db, "staff", u.id, body)
    return {"ok": True, "push_enabled": push_ready()}


@router.get("/me")
def me(u: StaffUser = Depends(current_staff)):
    return staff_auth.staff_view(u)


@router.get("/meta")
def meta(u: StaffUser = Depends(current_staff)):
    """Labels the dashboard needs (kept here so department names live only in departments.py)."""
    return {
        "departments": [{"code": k, "name": v} for k, v in DEPARTMENTS.items()],
        "real_departments": real_departments(),
        "categories": [{"code": k, "label": v[1], "department": v[0]} for k, v in CATEGORIES.items()
                       if k != "unclear"],
        "sla_hours": settings.sla_hours,
        "reopen_window_days": settings.reopen_window_days,
    }


# ---------------------------------------------------------------- lists
@router.get("/kpis")
def kpis(u: StaffUser = Depends(current_staff), db: Session = Depends(get_db)):
    return casework.kpis(db, u)


@router.get("/complaints")
def complaints(tab: str = "new", u: StaffUser = Depends(current_staff), db: Session = Depends(get_db)):
    return casework.list_complaints(db, u, tab)


@router.get("/complaints/{complaint_id}")
def complaint(complaint_id: str, u: StaffUser = Depends(current_staff), db: Session = Depends(get_db)):
    c = casework.get_for_staff(db, u, complaint_id)
    casework.open_for_staff(db, u, c)
    return casework.staff_detail(db, u, c)


@router.get("/complaints/{complaint_id}/images/{image_id}")
def image(complaint_id: str, image_id: str, u: StaffUser = Depends(current_staff), db: Session = Depends(get_db)):
    c = casework.get_for_staff(db, u, complaint_id)
    img = db.scalar(select(ComplaintImage).where(ComplaintImage.image_id == image_id))
    if not img or img.complaint_pk != c.id:
        # a master's admin may also open photos of reports linked to it
        if not img or img.complaint.master_complaint_id != c.complaint_id:
            raise HTTPException(404, "Image not found.")
    return RawResponse(storage.get(img.path), media_type="image/jpeg",
                       headers={"Cache-Control": "private, max-age=3600"})


# ---------------------------------------------------------------- actions
def _done(db: Session, u: StaffUser, c: Complaint) -> dict:
    return casework.staff_detail(db, u, c)


@router.post("/complaints/{complaint_id}/genuine")
def genuine(complaint_id: str, body: GenuineBody, u: StaffUser = Depends(current_staff),
            db: Session = Depends(get_db)):
    c = casework.get_for_staff(db, u, complaint_id, body.version, lock=True)
    return _done(db, u, casework.mark_genuine(db, u, c, body.worker, body.note))


@router.post("/complaints/{complaint_id}/assign")
def assign(complaint_id: str, body: AssignBody, u: StaffUser = Depends(current_staff), db: Session = Depends(get_db)):
    c = casework.get_for_staff(db, u, complaint_id, body.version, lock=True)
    return _done(db, u, casework.assign(db, u, c, body.worker))


@router.post("/complaints/{complaint_id}/reject")
def reject(complaint_id: str, body: ReasonBody, u: StaffUser = Depends(current_staff), db: Session = Depends(get_db)):
    c = casework.get_for_staff(db, u, complaint_id, body.version, lock=True)
    return _done(db, u, casework.reject(db, u, c, body.reason))


@router.post("/complaints/{complaint_id}/start")
def start(complaint_id: str, body: Versioned, u: StaffUser = Depends(current_staff), db: Session = Depends(get_db)):
    c = casework.get_for_staff(db, u, complaint_id, body.version, lock=True)
    return _done(db, u, casework.start(db, u, c))


@router.post("/complaints/{complaint_id}/resolve")
async def resolve(complaint_id: str, version: int = Form(...), note: str = Form(""),
                  photo: UploadFile | None = File(None), capture_info: str | None = Form(None),
                  u: StaffUser = Depends(current_staff), db: Session = Depends(get_db)):
    data = await photo.read() if photo else None
    c = casework.get_for_staff(db, u, complaint_id, version, lock=True)
    return _done(db, u, casework.resolve(db, u, c, data, note, capture_info))


@router.post("/complaints/{complaint_id}/transfer-request")
def transfer_request(complaint_id: str, body: TransferBody, u: StaffUser = Depends(current_staff),
                     db: Session = Depends(get_db)):
    c = casework.get_for_staff(db, u, complaint_id, body.version, lock=True)
    return _done(db, u, casework.request_transfer(db, u, c, body.to_department, body.reason))


@router.post("/complaints/{complaint_id}/triage-assign")
def triage_assign(complaint_id: str, body: TriageBody, u: StaffUser = Depends(current_staff),
                  db: Session = Depends(get_db)):
    c = casework.get_for_staff(db, u, complaint_id, body.version, lock=True)
    c = casework.triage_assign(db, u, c, body.category, body.note)
    return {"ok": True, "complaint_id": c.complaint_id, "department": c.department, "status": c.status}


@router.post("/complaints/{complaint_id}/link-duplicate")
def link_duplicate(complaint_id: str, body: LinkBody, u: StaffUser = Depends(current_staff),
                   db: Session = Depends(get_db)):
    c = casework.get_for_staff(db, u, complaint_id, body.version, lock=True)
    c = casework.link_duplicate(db, u, c, body.master_complaint_id)
    return {"ok": True, "complaint_id": c.complaint_id, "master_complaint_id": c.master_complaint_id}


# ---------------------------------------------------------------- transfers (triage desk, central admin)
@router.get("/transfers")
def transfers(status: str = "PENDING", u: StaffUser = Depends(require("TRIAGE_OFFICER", "CENTRAL_ADMIN")),
              db: Session = Depends(get_db)):
    rows = db.scalars(select(TransferRequest).where(TransferRequest.status == status.upper())
                      .order_by(TransferRequest.created_at.desc()).limit(200)).all()
    cs = {c.id: c for c in db.scalars(select(Complaint).where(Complaint.id.in_([t.complaint_pk for t in rows])))}
    return [casework.transfer_view(t, cs.get(t.complaint_pk)) for t in rows]


@router.post("/transfers/{request_id}/approve")
def approve(request_id: int, body: DecideBody, u: StaffUser = Depends(current_staff), db: Session = Depends(get_db)):
    tr = casework.decide_transfer(db, u, request_id, True, body.note)
    return {"ok": True, "status": tr.status}


@router.post("/transfers/{request_id}/deny")
def deny(request_id: int, body: DecideBody, u: StaffUser = Depends(current_staff), db: Session = Depends(get_db)):
    tr = casework.decide_transfer(db, u, request_id, False, body.note)
    return {"ok": True, "status": tr.status}


# ---------------------------------------------------------------- notifications (this desk only)
@router.get("/notifications")
def notifications(u: StaffUser = Depends(current_staff), db: Session = Depends(get_db)):
    if u.role not in ("DEPT_ADMIN", "TRIAGE_OFFICER"):
        return {"unread": 0, "items": []}
    q = select(Notification).where(Notification.department == u.department)
    unread = db.scalar(select(func.count()).select_from(Notification).where(
        Notification.department == u.department, Notification.read_at.is_(None)))
    rows = db.scalars(q.order_by(Notification.created_at.desc()).limit(50)).all()
    return {"unread": unread, "items": [{"id": n.id, "complaint_id": n.complaint_id, "type": n.type,
                                         "created_at": n.created_at.isoformat(), "read": n.read_at is not None}
                                        for n in rows]}


# ---------------------------------------------------------------- central dashboard
@router.get("/central/summary")
def central_summary(u: StaffUser = Depends(require("CENTRAL_ADMIN")), db: Session = Depends(get_db)):
    return casework.central_summary(db)
