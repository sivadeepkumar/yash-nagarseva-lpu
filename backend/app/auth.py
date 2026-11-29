"""Phase 1: citizen sign-in. Two ways, either is enough to report a problem:
  1. mobile OTP + Aadhaar (DEMO MODE, below), or
  2. Google sign-in (`google_login`): the browser/app gets a Google ID token, we check it with Google's keys.

Demo mode: the OTP is returned in the API response instead of being sent by SMS,
and Aadhaar is checked only for format + Verhoeff checksum. Real UIDAI Aadhaar
authentication needs government approval and a licensed AUA/KUA; plug it in at
`verify_aadhaar_with_uidai()`.
"""
import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Depends, Header, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .models import AadhaarVault, Citizen, OtpChallenge, SessionToken

MOBILE_RE = re.compile(r"^[6-9]\d{9}$")

# --- Verhoeff checksum (used by Aadhaar) ---
_D = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
    [2, 3, 4, 0, 1, 7, 8, 9, 5, 6], [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
    [4, 0, 1, 2, 3, 9, 5, 6, 7, 8], [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
    [6, 5, 9, 8, 7, 1, 0, 4, 3, 2], [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
    [8, 7, 6, 5, 9, 3, 2, 1, 0, 4], [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
]
_P = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
    [5, 8, 0, 3, 7, 9, 6, 1, 4, 2], [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
    [9, 4, 5, 3, 1, 2, 6, 8, 7, 0], [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
    [2, 7, 9, 3, 8, 0, 6, 4, 1, 5], [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
]


def verhoeff_valid(number: str) -> bool:
    c = 0
    for i, ch in enumerate(reversed(number)):
        c = _D[c][_P[i % 8][int(ch)]]
    return c == 0


def verhoeff_check_digit(number: str) -> str:
    """Return the digit to append so that number+digit is Verhoeff-valid (used in tests/demo)."""
    inv = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]
    c = 0
    for i, ch in enumerate(reversed(number)):
        c = _D[c][_P[(i + 1) % 8][int(ch)]]
    return str(inv[c])


def normalize_aadhaar(raw: str) -> str:
    return re.sub(r"[\s-]", "", raw or "")


def aadhaar_format_ok(aadhaar: str) -> bool:
    # 12 digits, does not start with 0 or 1, valid Verhoeff checksum
    return bool(re.fullmatch(r"[2-9]\d{11}", aadhaar)) and verhoeff_valid(aadhaar)


def verify_aadhaar_with_uidai(aadhaar: str, mobile: str) -> bool:
    """Plug real UIDAI authentication (via an approved AUA/KUA) here. Demo: always True."""
    return True


def _hmac(value: str) -> str:
    return hmac.new(settings.app_secret.encode(), value.encode(), hashlib.sha256).hexdigest()


def mask_mobile(m: str) -> str:
    return f"+91-{m[:2]}XXXXX{m[-3:]}"


# --- OTP ---
def create_otp(db: Session, mobile: str) -> str:
    if not MOBILE_RE.match(mobile):
        raise HTTPException(400, "Enter a valid 10-digit Indian mobile number.")
    hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)
    recent = db.scalar(
        select(func.count()).select_from(OtpChallenge)
        .where(OtpChallenge.mobile == mobile, OtpChallenge.created_at > hour_ago)
    )
    if recent >= settings.otp_max_per_hour:
        raise HTTPException(429, "Too many OTP requests. Try again in an hour.")
    otp = f"{secrets.randbelow(10**6):06d}"
    db.add(OtpChallenge(
        mobile=mobile, otp_hash=_hmac(mobile + otp),
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=settings.otp_ttl_s),
    ))
    db.commit()
    # Real mode: send `otp` via an SMS provider here.
    return otp


def check_otp(db: Session, mobile: str, otp: str) -> None:
    ch = db.scalar(
        select(OtpChallenge).where(OtpChallenge.mobile == mobile, OtpChallenge.used.is_(False))
        .order_by(OtpChallenge.created_at.desc()).limit(1)
    )
    if not ch or ch.expires_at < datetime.now(timezone.utc):
        raise HTTPException(400, "OTP expired. Request a new one.")
    if ch.attempts >= settings.otp_max_attempts:
        raise HTTPException(429, "Too many wrong attempts. Request a new OTP.")
    if not hmac.compare_digest(ch.otp_hash, _hmac(mobile + (otp or "").strip())):
        ch.attempts += 1
        db.commit()
        raise HTTPException(400, "Wrong OTP.")
    ch.used = True
    db.commit()


def register_or_login(db: Session, mobile: str, aadhaar_raw: str | None, consent: bool) -> Citizen:
    citizen = db.scalar(select(Citizen).where(Citizen.mobile == mobile))
    if citizen and citizen.aadhaar_verified:
        return citizen  # returning user: mobile OTP is enough

    aadhaar = normalize_aadhaar(aadhaar_raw or "")
    if not consent:
        raise HTTPException(400, "Consent for Aadhaar verification is required.")
    if not aadhaar_format_ok(aadhaar):
        raise HTTPException(400, "Aadhaar number is not valid. Check the 12 digits.")
    if not verify_aadhaar_with_uidai(aadhaar, mobile):
        raise HTTPException(400, "Aadhaar verification failed.")

    digest = _hmac("aadhaar:" + aadhaar)
    vault = db.scalar(select(AadhaarVault).where(AadhaarVault.aadhaar_hmac == digest))
    if vault:
        owner = db.scalar(select(Citizen).where(Citizen.aadhaar_vault_token == vault.token))
        if owner and owner.mobile != mobile:
            raise HTTPException(409, "This Aadhaar is already linked to another mobile number.")
    else:
        vault = AadhaarVault(token="adv_" + secrets.token_hex(8), aadhaar_hmac=digest)
        db.add(vault)
        db.flush()

    if not citizen:
        citizen = Citizen(mobile=mobile, mobile_masked=mask_mobile(mobile), citizen_ref="TEMP")
        db.add(citizen)
        db.flush()
        citizen.citizen_ref = f"CIT-{citizen.id:05d}"
    citizen.mobile_otp_verified = True
    citizen.aadhaar_verified = True
    citizen.aadhaar_vault_token = vault.token
    db.commit()
    return citizen


# --- Google sign-in ---
_google_http = None


def mask_email(email: str) -> str:
    name, _, domain = (email or "").partition("@")
    return f"{name[:2]}{'*' * max(3, len(name) - 2)}@{domain}" if domain else ""


def verify_google_token(credential: str) -> dict:
    """Check a Google ID token (signature, expiry, issuer, audience) and return its claims.
    Raises ValueError if it is not a valid token for our Client ID."""
    global _google_http
    from google.auth.transport import requests as g_requests
    from google.oauth2 import id_token
    if _google_http is None:
        _google_http = g_requests.Request()  # reuses one HTTP session; Google's keys are cached by HTTP headers
    return id_token.verify_oauth2_token(credential, _google_http, settings.google_client_id)


def google_login(db: Session, credential: str) -> Citizen:
    if not settings.google_client_id:
        raise HTTPException(404, "Google sign-in is not switched on.")
    try:
        claims = verify_google_token((credential or "").strip())
    except ValueError:
        raise HTTPException(401, "Google sign-in failed. Please try again.")
    sub, email = str(claims.get("sub") or ""), str(claims.get("email") or "")
    if not sub or not email or claims.get("email_verified") is not True:
        raise HTTPException(401, "Your Google account email is not verified.")

    citizen = db.scalar(select(Citizen).where(Citizen.google_sub == sub))
    if not citizen:
        citizen = Citizen(citizen_ref="TEMP", sign_in_method="google", google_sub=sub)
        db.add(citizen)
        db.flush()
        citizen.citizen_ref = f"CIT-{citizen.id:05d}"
    citizen.google_verified = True
    citizen.email_masked = mask_email(email)  # the full email is never stored
    db.commit()
    return citizen


def is_verified(citizen: Citizen) -> bool:
    return bool((citizen.mobile_otp_verified and citizen.aadhaar_verified) or citizen.google_verified)


def contact_masked(citizen: Citizen) -> str:
    return citizen.mobile_masked or citizen.email_masked or ""


def create_session(db: Session, citizen: Citizen) -> str:
    token = secrets.token_urlsafe(32)
    db.add(SessionToken(
        token=token, citizen_id=citizen.id,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=settings.session_ttl_h),
    ))
    db.commit()
    return token


def current_citizen(authorization: str = Header(default=""), db: Session = Depends(get_db)) -> Citizen:
    token = authorization.removeprefix("Bearer ").strip()
    sess = db.get(SessionToken, token) if token else None
    if not sess or sess.expires_at < datetime.now(timezone.utc):
        raise HTTPException(401, "Please sign in again.")
    citizen = db.get(Citizen, sess.citizen_id)
    if not citizen or not is_verified(citizen):
        raise HTTPException(403, "Only verified citizens can file complaints.")
    return citizen
