from datetime import datetime, timezone

from geoalchemy2 import Geography
from sqlalchemy import (
    Boolean, CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, String, Text, false as sa_false, text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def now() -> datetime:
    return datetime.now(timezone.utc)


class Citizen(Base):
    __tablename__ = "citizens"
    id: Mapped[int] = mapped_column(primary_key=True)
    citizen_ref: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    # Mobile + Aadhaar citizens have a mobile; Google citizens may not.
    mobile: Mapped[str | None] = mapped_column(String(15), unique=True, index=True, nullable=True)
    mobile_masked: Mapped[str | None] = mapped_column(String(20), nullable=True)
    mobile_otp_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    aadhaar_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    aadhaar_vault_token: Mapped[str | None] = mapped_column(String(40), nullable=True)
    # Google sign-in: the account's stable id ("sub") and a masked email. The full email is not stored.
    sign_in_method: Mapped[str] = mapped_column(String(10), default="mobile", server_default="mobile")  # mobile | google
    google_sub: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    email_masked: Mapped[str | None] = mapped_column(String(80), nullable=True)
    google_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default=sa_false())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class AadhaarVault(Base):
    """DEMO stand-in for UIDAI's Aadhaar Data Vault.

    Stores only an HMAC of the Aadhaar number (never the number itself) so we can
    enforce one-person-one-account. A real deployment must use a UIDAI-compliant
    Aadhaar Data Vault with HSM-held keys, and must not keep even this hash elsewhere.
    """
    __tablename__ = "aadhaar_vault"
    token: Mapped[str] = mapped_column(String(40), primary_key=True)
    aadhaar_hmac: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class OtpChallenge(Base):
    __tablename__ = "otp_challenges"
    id: Mapped[int] = mapped_column(primary_key=True)
    mobile: Mapped[str] = mapped_column(String(15), index=True)
    otp_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    used: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class SessionToken(Base):
    __tablename__ = "sessions"
    token: Mapped[str] = mapped_column(String(64), primary_key=True)
    citizen_id: Mapped[int] = mapped_column(ForeignKey("citizens.id"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Complaint(Base):
    __tablename__ = "complaints"
    id: Mapped[int] = mapped_column(primary_key=True)
    complaint_id: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    citizen_id: Mapped[int] = mapped_column(ForeignKey("citizens.id"), index=True)
    description: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(40), index=True)
    department: Mapped[str] = mapped_column(String(20), index=True)
    severity: Mapped[str] = mapped_column(String(10))
    confidence: Mapped[float] = mapped_column(Float)
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    location = mapped_column(Geography(geometry_type="POINT", srid=4326, spatial_index=False))
    ward: Mapped[str | None] = mapped_column(String(40), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="REGISTERED", index=True)
    routing_status: Mapped[str] = mapped_column(String(20))
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    master_complaint_id: Mapped[str | None] = mapped_column(String(24), nullable=True, index=True)
    reporter_count: Mapped[int] = mapped_column(Integer, default=1)
    meta: Mapped[dict] = mapped_column("metadata", JSONB)
    # Phase 3
    version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")  # optimistic lock
    assigned_to: Mapped[int | None] = mapped_column(ForeignKey("staff_users.id"), nullable=True, index=True)
    routed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sla_deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reopen_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)

    images = relationship("ComplaintImage", back_populates="complaint", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_complaints_location", "location", postgresql_using="gist"),
    )


class ComplaintImage(Base):
    __tablename__ = "complaint_images"
    id: Mapped[int] = mapped_column(primary_key=True)
    image_id: Mapped[str] = mapped_column(String(24), unique=True)
    complaint_pk: Mapped[int] = mapped_column(ForeignKey("complaints.id"), index=True)
    path: Mapped[str] = mapped_column(String(255))
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    phash: Mapped[str] = mapped_column(String(16), index=True)
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    captured_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    exif_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    exif_lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    kind: Mapped[str] = mapped_column(String(10), default="citizen", server_default="citizen")  # citizen | after
    uploaded_by: Mapped[str | None] = mapped_column(String(40), nullable=True)
    complaint = relationship("Complaint", back_populates="images")


class StatusHistory(Base):
    __tablename__ = "status_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    complaint_pk: Mapped[int] = mapped_column(ForeignKey("complaints.id"), index=True)
    status: Mapped[str] = mapped_column(String(20))
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor: Mapped[str] = mapped_column(String(40))
    citizen_note: Mapped[str | None] = mapped_column(Text, nullable=True)  # shown to the citizen; `note` is internal
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Notification(Base):
    """Outbox read by department admin portals. One row per department alert."""
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    department: Mapped[str] = mapped_column(String(20), index=True)
    complaint_id: Mapped[str] = mapped_column(String(24), index=True)
    type: Mapped[str] = mapped_column(String(30))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Ward(Base):
    """Optional ward boundaries (load with scripts/load_wards.py)."""
    __tablename__ = "wards"
    id: Mapped[int] = mapped_column(primary_key=True)
    ward_code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    geom = mapped_column(Geography(geometry_type="MULTIPOLYGON", srid=4326, spatial_index=False))

    __table_args__ = (Index("ix_wards_geom", "geom", postgresql_using="gist"),)


class StaffUser(Base):
    """Municipal staff. role: DEPT_ADMIN | FIELD_WORKER | TRIAGE_OFFICER | CENTRAL_ADMIN."""
    __tablename__ = "staff_users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    display_name: Mapped[str] = mapped_column(String(80))
    role: Mapped[str] = mapped_column(String(20))
    department: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)

    __table_args__ = (
        CheckConstraint("role IN ('DEPT_ADMIN','FIELD_WORKER','TRIAGE_OFFICER','CENTRAL_ADMIN')", name="ck_staff_role"),
    )
    failed_logins: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class StaffSession(Base):
    """Staff login session. Only a SHA-256 of the cookie value is stored."""
    __tablename__ = "staff_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    staff_id: Mapped[int] = mapped_column(ForeignKey("staff_users.id"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class TransferRequest(Base):
    """A department asks to hand a complaint to another department. Triage or central approves."""
    __tablename__ = "transfer_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    complaint_pk: Mapped[int] = mapped_column(ForeignKey("complaints.id"), index=True)
    from_department: Mapped[str] = mapped_column(String(20))
    to_department: Mapped[str] = mapped_column(String(20))
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(10), default="PENDING", index=True)  # PENDING|APPROVED|DENIED
    requested_by: Mapped[str] = mapped_column(String(40))
    decided_by: Mapped[str | None] = mapped_column(String(40), nullable=True)
    decision_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("uq_transfer_one_pending", "complaint_pk", unique=True, postgresql_where=text("status = 'PENDING'")),
    )


class DeviceToken(Base):
    """A phone that wants push notifications (Firebase Cloud Messaging token)."""
    __tablename__ = "device_tokens"
    id: Mapped[int] = mapped_column(primary_key=True)
    token: Mapped[str] = mapped_column(String(400), unique=True)
    owner_type: Mapped[str] = mapped_column(String(10))  # citizen | staff
    owner_id: Mapped[int] = mapped_column(Integer)
    platform: Mapped[str] = mapped_column(String(10))  # android | ios
    lang: Mapped[str] = mapped_column(String(5), default="en")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)

    __table_args__ = (Index("ix_device_tokens_owner", "owner_type", "owner_id"),)
