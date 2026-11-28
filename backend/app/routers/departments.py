"""Read-only department API (the 'send to admin portal' hand-off).

Each department gets its own API key (DEPARTMENT_API_KEYS). A key only opens its own
department's complaints and notifications, so one department never sees another's alerts.
Staff use the Phase 3 portal (/admin, routers/staff.py); this key-based API stays for integrations.
"""
import hmac
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import storage
from ..config import settings
from ..db import get_db
from ..departments import DEPARTMENTS
from ..models import Complaint, ComplaintImage, Notification

router = APIRouter(prefix="/api/departments", tags=["departments"])


def dept_guard(code: str, x_department_key: str = Header(default="")) -> str:
    code = code.upper()
    if code not in DEPARTMENTS:
        raise HTTPException(404, "Unknown department.")
    expected = settings.department_keys.get(code)
    if not expected or not hmac.compare_digest(expected, x_department_key):
        raise HTTPException(401, "Invalid department key.")
    return code


@router.get("")
def list_departments():
    return [{"code": k, "name": v} for k, v in DEPARTMENTS.items()]


@router.get("/{code}/notifications")
def notifications(code: str = Depends(dept_guard), unread_only: bool = True, db: Session = Depends(get_db)):
    q = select(Notification).where(Notification.department == code)
    if unread_only:
        q = q.where(Notification.read_at.is_(None))
    rows = db.scalars(q.order_by(Notification.created_at.desc()).limit(200)).all()
    return [{"id": n.id, "complaint_id": n.complaint_id, "type": n.type,
             "created_at": n.created_at.isoformat(), "read": n.read_at is not None} for n in rows]


@router.post("/{code}/notifications/{nid}/read")
def mark_read(nid: int, code: str = Depends(dept_guard), db: Session = Depends(get_db)):
    n = db.get(Notification, nid)
    if not n or n.department != code:
        raise HTTPException(404, "Notification not found.")
    n.read_at = datetime.now(timezone.utc)
    db.commit()
    return {"ok": True}


@router.get("/{code}/complaints")
def complaints(code: str = Depends(dept_guard), status: str | None = None, include_duplicates: bool = False,
               db: Session = Depends(get_db)):
    q = select(Complaint).where(Complaint.department == code)
    if status:
        q = q.where(Complaint.status == status.upper())
    if not include_duplicates:
        q = q.where(Complaint.is_duplicate.is_(False))
    rows = db.scalars(q.order_by(Complaint.created_at.desc()).limit(500)).all()
    out = []
    for c in rows:
        m = dict(c.meta)
        m["status"] = c.status
        m["duplicate"] = {**m.get("duplicate", {}), "reporter_count": c.reporter_count}
        out.append(m)
    return out


@router.get("/{code}/complaints/{complaint_id}/images/{image_id}")
def image(complaint_id: str, image_id: str, code: str = Depends(dept_guard), db: Session = Depends(get_db)):
    img = db.scalar(select(ComplaintImage).where(ComplaintImage.image_id == image_id))
    if not img or img.complaint.complaint_id != complaint_id or img.complaint.department != code:
        raise HTTPException(404, "Image not found.")
    return Response(storage.get(img.path), media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})
