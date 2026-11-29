"""Messages to citizens and field workers.

SMS (demo): the text is written to the log with the mobile masked. To send real SMS, call a provider
(MSG91, Twilio, ...) in `send_sms`. In India the sender ID and templates must be DLT-registered first.

Push (mobile app): Firebase Cloud Messaging HTTP v1. Off until PUSH_ENABLED=true, FCM_PROJECT_ID is set and
the service-account file exists. Pushes are queued on the database session and sent only AFTER the
transaction commits, in a background thread, so a rolled-back change never notifies anyone.
"""
import json
import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from sqlalchemy import delete, event, select
from sqlalchemy.orm import Session, object_session

from .config import settings
from .models import Citizen, DeviceToken, StaffUser

log = logging.getLogger("nagarseva.notify")
_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="push")
_creds = None
_creds_lock = threading.Lock()

# Push texts in the app's three languages (title by event, body = complaint id + title).
TEXTS = {
    "en": {"REGISTERED": "Complaint registered", "UNDER_REVIEW": "Being checked by the department",
           "ASSIGNED": "Field worker assigned", "IN_PROGRESS": "Work started on site", "RESOLVED": "Problem fixed",
           "REJECTED": "Complaint not accepted", "REOPENED": "Complaint reopened", "CLOSED": "Complaint closed",
           "NEW_JOB": "New job assigned to you"},
    "hi": {"REGISTERED": "शिकायत दर्ज हो गई", "UNDER_REVIEW": "विभाग जाँच कर रहा है",
           "ASSIGNED": "फ़ील्ड कर्मचारी नियुक्त", "IN_PROGRESS": "काम शुरू हो गया", "RESOLVED": "समस्या ठीक कर दी गई",
           "REJECTED": "शिकायत स्वीकार नहीं हुई", "REOPENED": "शिकायत फिर से खोली गई", "CLOSED": "शिकायत बंद",
           "NEW_JOB": "आपको नया काम सौंपा गया"},
    "te": {"REGISTERED": "ఫిర్యాదు నమోదైంది", "UNDER_REVIEW": "విభాగం పరిశీలిస్తోంది",
           "ASSIGNED": "ఫీల్డ్ సిబ్బందిని నియమించారు", "IN_PROGRESS": "పని మొదలైంది", "RESOLVED": "సమస్య పరిష్కరించబడింది",
           "REJECTED": "ఫిర్యాదు అంగీకరించబడలేదు", "REOPENED": "ఫిర్యాదు మళ్లీ తెరవబడింది", "CLOSED": "ఫిర్యాదు ముగిసింది",
           "NEW_JOB": "మీకు కొత్త పని అప్పగించారు"},
}


def push_ready() -> bool:
    return bool(settings.push_enabled and settings.fcm_project_id and Path(settings.fcm_service_account_file).exists())


# ---------------------------------------------------------------- public helpers
def send_sms(citizen: Citizen, text: str) -> None:
    # Plug a real SMS provider in here. Never log the full mobile number.
    if not citizen.mobile:  # Google sign-in citizens: push and in-app updates only
        return
    log.info("SMS (demo, not sent) to %s: %s", citizen.mobile_masked, text)


def tell_citizen(citizen: Citizen, complaint_id: str, status: str, text: str) -> None:
    """SMS (logged) + push to the citizen's phones, after commit."""
    send_sms(citizen, f"{complaint_id}: {text}")
    _queue(object_session(citizen), "citizen", citizen.id, complaint_id, status)


def tell_worker(worker: StaffUser, complaint_id: str) -> None:
    _queue(object_session(worker), "staff", worker.id, complaint_id, "NEW_JOB")


# ---------------------------------------------------------------- queue until commit
def _queue(db: Session | None, owner_type: str, owner_id: int, complaint_id: str, event_code: str) -> None:
    if db is None or not push_ready():
        return
    db.info.setdefault("push_queue", []).append((owner_type, owner_id, complaint_id, event_code))


@event.listens_for(Session, "after_commit")
def _after_commit(db: Session):
    queue = db.info.pop("push_queue", None)
    if not queue:
        return
    # Read the device tokens now (the session is still usable), send in the background.
    from .db import SessionLocal
    with SessionLocal() as s:
        jobs = []
        for owner_type, owner_id, cid, code in queue:
            for d in s.scalars(select(DeviceToken).where(DeviceToken.owner_type == owner_type,
                                                         DeviceToken.owner_id == owner_id)):
                jobs.append((d.token, d.lang, cid, code))
    for job in jobs:
        _pool.submit(_send_one, *job)


@event.listens_for(Session, "after_rollback")
def _after_rollback(db: Session):
    db.info.pop("push_queue", None)


# ---------------------------------------------------------------- FCM
def _access_token() -> str:
    global _creds
    import google.auth.transport.requests
    from google.oauth2 import service_account
    with _creds_lock:
        if _creds is None:
            _creds = service_account.Credentials.from_service_account_file(
                settings.fcm_service_account_file, scopes=["https://www.googleapis.com/auth/firebase.messaging"])
        if not _creds.valid:
            _creds.refresh(google.auth.transport.requests.Request())
        return _creds.token


def build_message(token: str, lang: str, complaint_id: str, code: str) -> dict:
    texts = TEXTS.get(lang, TEXTS["en"])
    title = texts.get(code, TEXTS["en"].get(code, code))
    return {"message": {
        "token": token,
        "notification": {"title": title, "body": complaint_id},
        "data": {"complaint_id": complaint_id, "event": code},
        "android": {"priority": "high"},
        "apns": {"payload": {"aps": {"sound": "default"}}},
    }}


def _send_one(token: str, lang: str, complaint_id: str, code: str) -> None:
    import httpx
    try:
        r = httpx.post(f"https://fcm.googleapis.com/v1/projects/{settings.fcm_project_id}/messages:send",
                       headers={"Authorization": f"Bearer {_access_token()}"},
                       content=json.dumps(build_message(token, lang, complaint_id, code)), timeout=10)
        if r.status_code in (400, 404) and ("UNREGISTERED" in r.text or "INVALID_ARGUMENT" in r.text):
            from .db import SessionLocal
            with SessionLocal() as s:  # the app was uninstalled or the token expired
                s.execute(delete(DeviceToken).where(DeviceToken.token == token))
                s.commit()
        elif r.status_code >= 400:
            log.warning("push failed (%s): %s", r.status_code, r.text[:200])
    except Exception as e:
        log.warning("push failed: %s", e)
