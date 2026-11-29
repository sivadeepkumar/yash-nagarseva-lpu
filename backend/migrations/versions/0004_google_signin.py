"""Citizens can sign in with Google (no mobile or Aadhaar needed).

Revision ID: 0004_google_signin
Revises: 0003_mobile
Create Date: 2026-11-29
"""
import sqlalchemy as sa
from alembic import op

revision = "0004_google_signin"
down_revision = "0003_mobile"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column("citizens", "mobile", existing_type=sa.String(15), nullable=True)
    op.alter_column("citizens", "mobile_masked", existing_type=sa.String(20), nullable=True)
    op.add_column("citizens", sa.Column("sign_in_method", sa.String(10), nullable=False, server_default="mobile"))
    op.add_column("citizens", sa.Column("google_sub", sa.String(64), nullable=True))
    op.add_column("citizens", sa.Column("email_masked", sa.String(80), nullable=True))
    op.add_column("citizens", sa.Column("google_verified", sa.Boolean, nullable=False, server_default=sa.false()))
    op.create_unique_constraint("citizens_google_sub_key", "citizens", ["google_sub"])


def downgrade():
    op.drop_constraint("citizens_google_sub_key", "citizens", type_="unique")
    for col in ("google_verified", "email_masked", "google_sub", "sign_in_method"):
        op.drop_column("citizens", col)
    # Fails if Google-only citizens exist (they have no mobile); remove them first.
    op.alter_column("citizens", "mobile_masked", existing_type=sa.String(20), nullable=False)
    op.alter_column("citizens", "mobile", existing_type=sa.String(15), nullable=False)
