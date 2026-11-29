from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import auth, casework, devices, storage
from ..devices import DeviceBody
from ..notify import push_ready
from ..config import settings
from ..db import get_db
from ..models import Citizen, Complaint, ComplaintImage, SessionToken
from ..pipeline import citizen_view, submit_complaint

router = APIRouter(prefix="/api", tags=["citizen"])


class OtpRequest(BaseModel):
    mobile: str


class ReopenRequest(BaseModel):
    reason: str = ""


def _view(db: Session, c: Complaint) -> dict:
    return {**citizen_view(c), **casework.citizen_timeline(db, c)}


class VerifyRequest(BaseModel):
    mobile: str
    otp: str
    aadhaar: str | None = None
    consent: bool = False


@router.post("/auth/request-otp")
def request_otp(body: OtpRequest, db: Session = Depends(get_db)):
    mobile = body.mobile.strip().removeprefix("+91").strip()
    otp = auth.create_otp(db, mobile)
    existing = db.scalar(select(Citizen).where(Citizen.mobile == mobile))
    resp = {
        "sent": True,
        "mobile_masked": auth.mask_mobile(mobile),
        "needs_aadhaar": not (existing and existing.aadhaar_verified),
    }
    if settings.otp_demo_mode:
        resp["demo_otp"] = otp  # DEMO ONLY - never return the OTP in production
    return resp


@router.post("/auth/verify")
def verify(body: VerifyRequest, db: Session = Depends(get_db)):
    mobile = body.mobile.strip().removeprefix("+91").strip()
    auth.check_otp(db, mobile, body.otp)
    citizen = auth.register_or_login(db, mobile, body.aadhaar, body.consent)
    token = auth.create_session(db, citizen)
    return {"token": token, **_who(citizen)}


class GoogleRequest(BaseModel):
    credential: str  # the Google ID token from the "Sign in with Google" button or the app


@router.get("/auth/config")
def auth_config():
    """What the sign-in page should offer. The Client ID is public (it is in every Google button)."""
    return {"google_client_id": settings.google_client_id or None, "otp_demo_mode": settings.otp_demo_mode}


@router.post("/auth/google")
def google_sign_in(body: GoogleRequest, db: Session = Depends(get_db)):
    citizen = auth.google_login(db, body.credential)
    token = auth.create_session(db, citizen)
    return {"token": token, **_who(citizen)}


def _who(citizen: Citizen) -> dict:
    return {"citizen_ref": citizen.citizen_ref, "sign_in_method": citizen.sign_in_method,
            "mobile_masked": citizen.mobile_masked, "email_masked": citizen.email_masked,
            "contact_masked": auth.contact_masked(citizen), "verified": True}


@router.post("/devices")
def register_device(body: DeviceBody, citizen: Citizen = Depends(auth.current_citizen), db: Session = Depends(get_db)):
    devices.register(db, "citizen", citizen.id, body)
    return {"ok": True, "push_enabled": push_ready()}


@router.post("/auth/logout")
def citizen_logout(authorization: str = Header(default=""), db: Session = Depends(get_db)):
    """End this phone's session and stop its push notifications."""
    token = authorization.removeprefix("Bearer ").strip()
    sess = db.get(SessionToken, token) if token else None
    if sess:
        db.delete(sess)
        db.commit()
    return {"ok": True}


@router.get("/me")
def me(citizen: Citizen = Depends(auth.current_citizen)):
    return _who(citizen)


@router.post("/complaints")
async def create_complaint(
    description: str = Form(...),
    latitude: float = Form(...),
    longitude: float = Form(...),
    accuracy_m: float | None = Form(None),
    landmark: str | None = Form(None),
    photos: list[UploadFile] = File(...),
    capture_info: str | None = Form(None),
    citizen: Citizen = Depends(auth.current_citizen),
    db: Session = Depends(get_db),
):
    if len(photos) > settings.max_images:
        raise HTTPException(400, f"Maximum {settings.max_images} photos.")
    files = [await p.read() for p in photos]
    c = submit_complaint(db, citizen, description, latitude, longitude, accuracy_m,
                         (landmark or "").strip() or None, files, capture_info)
    return _view(db, c)


@router.get("/complaints")
def my_complaints(citizen: Citizen = Depends(auth.current_citizen), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Complaint).where(Complaint.citizen_id == citizen.id).order_by(Complaint.created_at.desc())
    ).all()
    return [_view(db, c) for c in rows]


@router.get("/complaints/{complaint_id}")
def get_complaint(complaint_id: str, citizen: Citizen = Depends(auth.current_citizen), db: Session = Depends(get_db)):
    c = db.scalar(select(Complaint).where(Complaint.complaint_id == complaint_id))
    if not c or c.citizen_id != citizen.id:
        raise HTTPException(404, "Complaint not found.")
    return _view(db, c)


@router.post("/complaints/{complaint_id}/reopen")
def reopen(complaint_id: str, body: ReopenRequest, citizen: Citizen = Depends(auth.current_citizen),
           db: Session = Depends(get_db)):
    casework.reopen(db, citizen, complaint_id, body.reason)
    c = db.scalar(select(Complaint).where(Complaint.complaint_id == complaint_id))
    db.refresh(c)
    return _view(db, c)


@router.get("/complaints/{complaint_id}/images/{image_id}")
def get_image(complaint_id: str, image_id: str, citizen: Citizen = Depends(auth.current_citizen),
              db: Session = Depends(get_db)):
    img = db.scalar(select(ComplaintImage).where(ComplaintImage.image_id == image_id))
    if not img or img.complaint.complaint_id != complaint_id or not casework.citizen_can_see_image(db, citizen, img):
        raise HTTPException(404, "Image not found.")
    return Response(storage.get(img.path), media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})
