"""Mobile app: push notification device tokens.

Revision ID: 0003_mobile
Revises: 0002_phase3
Create Date: 2026-11-28
"""
import sqlalchemy as sa
from alembic import op

revision = "0003_mobile"
down_revision = "0002_phase3"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "device_tokens",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("token", sa.String(400), nullable=False, unique=True),
        sa.Column("owner_type", sa.String(10), nullable=False),
        sa.Column("owner_id", sa.Integer, nullable=False),
        sa.Column("platform", sa.String(10), nullable=False),
        sa.Column("lang", sa.String(5), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_device_tokens_owner", "device_tokens", ["owner_type", "owner_id"])


def downgrade():
    op.drop_table("device_tokens")
