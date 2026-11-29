"""Staff accounts (Phase 3): password login, httpOnly session cookie, roles.

Separate from citizen login: citizens use a Bearer token from Google sign-in; staff use a cookie.
Writes also need the header `X-Requested-With: nagarseva` (a simple CSRF guard on top of SameSite=Strict).
"""
import hashlib
import logging
import secrets
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Cookie, Depends, Header, HTTPException, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .departments import DEPARTMENTS, ROLES, TRIAGE, real_departments
from .models import StaffSession, StaffUser
from .workflow import now

COOKIE = "ns_staff"
CSRF_HEADER_VALUE = "nagarseva"
log = logging.getLogger("nagarseva.staff")
_ph = PasswordHasher()
_DUMMY_HASH = _ph.hash("not-a-real-password")


def hash_password(pw: str) -> str:
    if len(pw or "") < 8:
        raise ValueError("Password must be at least 8 characters.")
    return _ph.hash(pw)


def _verify(stored: str, pw: str) -> bool:
    try:
        return _ph.verify(stored, pw)
    except (VerificationError, InvalidHashError):
        return False


def _sha(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def validate_role(role: str, department: str | None) -> tuple[str, str | None]:
    role = (role or "").upper()
    department = (department or "").upper() or None
    if role not in ROLES:
        raise ValueError(f"role must be one of {', '.join(ROLES)}")
    if role == "CENTRAL_ADMIN":
        return role, None
    if role == "TRIAGE_OFFICER":
        return role, TRIAGE
    if department not in real_departments():
        raise ValueError(f"department must be one of {', '.join(real_departments())}")
    return role, department


def create_staff(db: Session, username: str, password: str, display_name: str, role: str,
                 department: str | None) -> StaffUser:
    role, department = validate_role(role, department)
    username = username.strip().lower()
    if db.scalar(select(StaffUser).where(StaffUser.username == username)):
        raise ValueError(f"username '{username}' already exists")
    u = StaffUser(username=username, password_hash=hash_password(password), display_name=display_name.strip(),
                  role=role, department=department, active=True, failed_logins=0)
    db.add(u)
    db.commit()
    return u


def login(db: Session, username: str, password: str, response: Response | None) -> tuple[StaffUser, str]:
    """Check the password. With a response: set the browser cookie. Returns (user, session token)."""
    u = db.scalar(select(StaffUser).where(StaffUser.username == (username or "").strip().lower()))
    if u and u.locked_until and u.locked_until > now():
        raise HTTPException(429, "Too many wrong passwords. Try again later.")
    if not u or not u.active:
        _verify(_DUMMY_HASH, password or "")  # same timing whether or not the user exists
        raise HTTPException(401, "Wrong username or password.")
    if not _verify(u.password_hash, password or ""):
        u.failed_logins += 1
        if u.failed_logins >= settings.staff_max_failed_logins:
            u.locked_until = now() + timedelta(minutes=settings.staff_lock_minutes)
            u.failed_logins = 0
        db.commit()
        raise HTTPException(401, "Wrong username or password.")
    u.failed_logins, u.locked_until = 0, None
    if _ph.check_needs_rehash(u.password_hash):
        u.password_hash = _ph.hash(password)
    db.execute(delete(StaffSession).where(StaffSession.expires_at < now()))
    token = secrets.token_urlsafe(32)
    db.add(StaffSession(token_hash=_sha(token), staff_id=u.id,
                        expires_at=now() + timedelta(hours=settings.staff_session_ttl_h)))
    db.commit()
    if response is not None:
        response.set_cookie(COOKIE, token, httponly=True, samesite="strict", secure=settings.staff_cookie_secure,
                            max_age=settings.staff_session_ttl_h * 3600, path="/")
    log.info("staff login: %s (%s)%s", u.username, u.role, "" if response is not None else " [app]")
    return u, token


def logout(db: Session, token: str | None, response: Response | None) -> None:
    if token:
        db.execute(delete(StaffSession).where(StaffSession.token_hash == _sha(token)))
        db.commit()
    if response is not None:
        response.delete_cookie(COOKIE, path="/")


def current_staff(request: Request, ns_staff: str | None = Cookie(default=None),
                  x_requested_with: str | None = Header(default=None),
                  authorization: str | None = Header(default=None),
                  db: Session = Depends(get_db)) -> StaffUser:
    """Browser: httpOnly cookie (+ CSRF header on writes). Mobile app: `Authorization: Bearer <token>`."""
    bearer = (authorization or "").removeprefix("Bearer ").strip() if (authorization or "").startswith("Bearer ") else ""
    token = bearer or ns_staff
    sess = db.get(StaffSession, _sha(token)) if token else None
    if not sess or sess.expires_at < now():
        raise HTTPException(401, "Please log in.")
    u = db.get(StaffUser, sess.staff_id)
    if not u or not u.active:
        raise HTTPException(401, "Please log in.")
    # A bearer token is never sent automatically by a browser, so only cookie writes need the CSRF header.
    if not bearer and request.method not in ("GET", "HEAD", "OPTIONS") and x_requested_with != CSRF_HEADER_VALUE:
        raise HTTPException(403, "Missing X-Requested-With header.")
    return u


def require(*roles: str):
    def dep(u: StaffUser = Depends(current_staff)) -> StaffUser:
        if u.role not in roles:
            raise HTTPException(403, "Your role can't do this.")
        return u
    return dep


def staff_view(u: StaffUser) -> dict:
    return {"username": u.username, "display_name": u.display_name, "role": u.role,
            "department": u.department, "department_name": DEPARTMENTS.get(u.department or "", "All departments")}


def seed_demo_staff(db: Session) -> int:
    """Create demo accounts (only when SEED_DEMO_STAFF=true). Existing usernames are left alone."""
    if not (settings.seed_demo_staff and settings.demo_staff_password):
        return 0
    wanted = [("central.admin", "Central Admin", "CENTRAL_ADMIN", None),
              ("triage.officer", "Triage Officer", "TRIAGE_OFFICER", TRIAGE)]
    for d in real_departments():
        short = d.lower().split("_")[0]
        name = DEPARTMENTS[d].split(" ")[0].rstrip(",/")
        wanted += [(f"{short}.admin", f"{name} Admin", "DEPT_ADMIN", d),
                   (f"{short}.worker1", f"{name} Worker 1", "FIELD_WORKER", d),
                   (f"{short}.worker2", f"{name} Worker 2", "FIELD_WORKER", d)]
    made = 0
    for username, display, role, dept in wanted:
        if not db.scalar(select(StaffUser.id).where(StaffUser.username == username)):
            create_staff(db, username, settings.demo_staff_password, display, role, dept)
            made += 1
    if made:
        log.info("seeded %d demo staff accounts", made)
    return made
