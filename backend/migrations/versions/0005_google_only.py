"""Citizens sign in with Google + Aadhaar only: remove the phone number / OTP sign-in.

Drops the OTP table and the citizens' mobile columns. Existing citizens who signed up with a mobile number keep
their rows and complaints (staff still see them) but can no longer sign in.

Revision ID: 0005_google_only
Revises: 0004_google_signin
Create Date: 2026-11-29
"""
import sqlalchemy as sa
from alembic import op

revision = "0005_google_only"
down_revision = "0004_google_signin"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade():
    op.drop_index("ix_otp_challenges_mobile", table_name="otp_challenges")
    op.drop_table("otp_challenges")
    op.drop_index("ix_citizens_mobile", table_name="citizens")
    for col in ("mobile", "mobile_masked", "mobile_otp_verified", "sign_in_method"):
        op.drop_column("citizens", col)


def downgrade():
    op.add_column("citizens", sa.Column("sign_in_method", sa.String(10), nullable=False, server_default="google"))
    op.add_column("citizens", sa.Column("mobile_otp_verified", sa.Boolean, nullable=False, server_default=sa.false()))
    op.add_column("citizens", sa.Column("mobile_masked", sa.String(20), nullable=True))
    op.add_column("citizens", sa.Column("mobile", sa.String(15), nullable=True))
    op.create_index("ix_citizens_mobile", "citizens", ["mobile"], unique=True)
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
