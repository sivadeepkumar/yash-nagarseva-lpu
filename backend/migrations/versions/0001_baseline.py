"""Baseline: the schema as it was before Phase 3 (Phase 1 + Phase 2).

Revision ID: 0001_baseline
Revises:
Create Date: 2026-11-28
"""
import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geography
from sqlalchemy.dialects.postgresql import JSONB

revision = "0001_baseline"
down_revision = None
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.execute("CREATE SEQUENCE IF NOT EXISTS complaint_seq START 1")

    op.create_table(
        "citizens",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("citizen_ref", sa.String(20), nullable=False),
        sa.Column("mobile", sa.String(15), nullable=False),
        sa.Column("mobile_masked", sa.String(20), nullable=False),
        sa.Column("mobile_otp_verified", sa.Boolean, nullable=False),
        sa.Column("aadhaar_verified", sa.Boolean, nullable=False),
        sa.Column("aadhaar_vault_token", sa.String(40)),
        sa.Column("created_at", TZ, nullable=False),
    )
    op.create_index("ix_citizens_citizen_ref", "citizens", ["citizen_ref"], unique=True)
    op.create_index("ix_citizens_mobile", "citizens", ["mobile"], unique=True)

    op.create_table(
        "aadhaar_vault",
        sa.Column("token", sa.String(40), primary_key=True),
        sa.Column("aadhaar_hmac", sa.String(64), nullable=False, unique=True),
        sa.Column("created_at", TZ, nullable=False),
    )

    op.create_table(
        "otp_challenges",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("mobile", sa.String(15), nullable=False),
        sa.Column("otp_hash", sa.String(64), nullable=False),
        sa.Column("expires_at", TZ, nullable=False),
        sa.Column("attempts", sa.Integer, nullable=False),
        sa.Column("used", sa.Boolean, nullable=False),
        sa.Column("created_at", TZ, nullable=False),
    )
    op.create_index("ix_otp_challenges_mobile", "otp_challenges", ["mobile"])

    op.create_table(
        "sessions",
        sa.Column("token", sa.String(64), primary_key=True),
        sa.Column("citizen_id", sa.Integer, sa.ForeignKey("citizens.id"), nullable=False),
        sa.Column("expires_at", TZ, nullable=False),
    )

    op.create_table(
        "complaints",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("complaint_id", sa.String(24), nullable=False),
        sa.Column("citizen_id", sa.Integer, sa.ForeignKey("citizens.id"), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("category", sa.String(40), nullable=False),
        sa.Column("department", sa.String(20), nullable=False),
        sa.Column("severity", sa.String(10), nullable=False),
        sa.Column("confidence", sa.Float, nullable=False),
        sa.Column("latitude", sa.Float, nullable=False),
        sa.Column("longitude", sa.Float, nullable=False),
        sa.Column("location", Geography(geometry_type="POINT", srid=4326, spatial_index=False)),
        sa.Column("ward", sa.String(40)),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("routing_status", sa.String(20), nullable=False),
        sa.Column("is_duplicate", sa.Boolean, nullable=False),
        sa.Column("master_complaint_id", sa.String(24)),
        sa.Column("reporter_count", sa.Integer, nullable=False),
        sa.Column("metadata", JSONB, nullable=False),
        sa.Column("created_at", TZ, nullable=False),
        sa.Column("updated_at", TZ, nullable=False),
    )
    op.create_index("ix_complaints_complaint_id", "complaints", ["complaint_id"], unique=True)
    for col in ("citizen_id", "category", "department", "status", "master_complaint_id"):
        op.create_index(f"ix_complaints_{col}", "complaints", [col])
    op.create_index("ix_complaints_location", "complaints", ["location"], postgresql_using="gist")

    op.create_table(
        "complaint_images",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("image_id", sa.String(24), nullable=False, unique=True),
        sa.Column("complaint_pk", sa.Integer, sa.ForeignKey("complaints.id"), nullable=False),
        sa.Column("path", sa.String(255), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("phash", sa.String(16), nullable=False),
        sa.Column("width", sa.Integer, nullable=False),
        sa.Column("height", sa.Integer, nullable=False),
        sa.Column("captured_at", TZ),
        sa.Column("exif_lat", sa.Float),
        sa.Column("exif_lng", sa.Float),
    )
    for col in ("complaint_pk", "sha256", "phash"):
        op.create_index(f"ix_complaint_images_{col}", "complaint_images", [col])

    op.create_table(
        "status_history",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("complaint_pk", sa.Integer, sa.ForeignKey("complaints.id"), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("note", sa.Text),
        sa.Column("actor", sa.String(40), nullable=False),
        sa.Column("at", TZ, nullable=False),
    )
    op.create_index("ix_status_history_complaint_pk", "status_history", ["complaint_pk"])

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("department", sa.String(20), nullable=False),
        sa.Column("complaint_id", sa.String(24), nullable=False),
        sa.Column("type", sa.String(30), nullable=False),
        sa.Column("created_at", TZ, nullable=False),
        sa.Column("read_at", TZ),
    )
    op.create_index("ix_notifications_department", "notifications", ["department"])
    op.create_index("ix_notifications_complaint_id", "notifications", ["complaint_id"])

    op.create_table(
        "wards",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("ward_code", sa.String(40), nullable=False, unique=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("geom", Geography(geometry_type="MULTIPOLYGON", srid=4326, spatial_index=False)),
    )
    op.create_index("ix_wards_geom", "wards", ["geom"], postgresql_using="gist")


def downgrade():
    for t in ("wards", "notifications", "status_history", "complaint_images", "complaints",
              "sessions", "otp_challenges", "aadhaar_vault", "citizens"):
        op.drop_table(t)
    op.execute("DROP SEQUENCE IF EXISTS complaint_seq")
