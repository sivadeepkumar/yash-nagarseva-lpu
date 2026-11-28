"""Phase 3: staff accounts, workflow columns, transfer requests, after-photos, citizen-facing notes.

Revision ID: 0002_phase3
Revises: 0001_baseline
Create Date: 2026-11-28
"""
import sqlalchemy as sa
from alembic import op

revision = "0002_phase3"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade():
    op.create_table(
        "staff_users",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("username", sa.String(40), nullable=False),
        sa.Column("password_hash", sa.String(200), nullable=False),
        sa.Column("display_name", sa.String(80), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("department", sa.String(20)),
        sa.Column("active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("failed_logins", sa.Integer, nullable=False, server_default="0"),
        sa.Column("locked_until", TZ),
        sa.Column("created_at", TZ, nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("role IN ('DEPT_ADMIN','FIELD_WORKER','TRIAGE_OFFICER','CENTRAL_ADMIN')",
                           name="ck_staff_role"),
    )
    op.create_index("ix_staff_users_username", "staff_users", ["username"], unique=True)
    op.create_index("ix_staff_users_department", "staff_users", ["department"])

    op.create_table(
        "staff_sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("staff_id", sa.Integer, sa.ForeignKey("staff_users.id"), nullable=False),
        sa.Column("expires_at", TZ, nullable=False),
    )
    op.create_index("ix_staff_sessions_staff_id", "staff_sessions", ["staff_id"])

    op.add_column("complaints", sa.Column("version", sa.Integer, nullable=False, server_default="1"))
    op.add_column("complaints", sa.Column("assigned_to", sa.Integer, sa.ForeignKey("staff_users.id")))
    op.add_column("complaints", sa.Column("routed_at", TZ))
    op.add_column("complaints", sa.Column("sla_deadline", TZ))
    op.add_column("complaints", sa.Column("resolved_at", TZ))
    op.add_column("complaints", sa.Column("reopen_count", sa.Integer, nullable=False, server_default="0"))
    op.create_index("ix_complaints_assigned_to", "complaints", ["assigned_to"])
    op.create_index("ix_complaints_sla_deadline", "complaints", ["sla_deadline"])
    # Existing complaints: SLA clock starts at creation.
    op.execute("""
        UPDATE complaints SET routed_at = created_at,
          sla_deadline = created_at + (CASE severity WHEN 'CRITICAL' THEN 24 WHEN 'HIGH' THEN 48
                                       WHEN 'MEDIUM' THEN 72 ELSE 168 END) * interval '1 hour'
        WHERE sla_deadline IS NULL
    """)

    op.add_column("complaint_images", sa.Column("kind", sa.String(10), nullable=False, server_default="citizen"))
    op.add_column("complaint_images", sa.Column("uploaded_by", sa.String(40)))

    op.add_column("status_history", sa.Column("citizen_note", sa.Text))

    op.create_table(
        "transfer_requests",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("complaint_pk", sa.Integer, sa.ForeignKey("complaints.id"), nullable=False),
        sa.Column("from_department", sa.String(20), nullable=False),
        sa.Column("to_department", sa.String(20), nullable=False),
        sa.Column("reason", sa.Text, nullable=False),
        sa.Column("status", sa.String(10), nullable=False, server_default="PENDING"),
        sa.Column("requested_by", sa.String(40), nullable=False),
        sa.Column("decided_by", sa.String(40)),
        sa.Column("decision_note", sa.Text),
        sa.Column("created_at", TZ, nullable=False, server_default=sa.func.now()),
        sa.Column("decided_at", TZ),
    )
    op.create_index("ix_transfer_requests_complaint_pk", "transfer_requests", ["complaint_pk"])
    op.create_index("ix_transfer_requests_status", "transfer_requests", ["status"])
    # At most one pending transfer per complaint.
    op.create_index("uq_transfer_one_pending", "transfer_requests", ["complaint_pk"], unique=True,
                    postgresql_where=sa.text("status = 'PENDING'"))


def downgrade():
    op.drop_table("transfer_requests")
    op.drop_column("status_history", "citizen_note")
    op.drop_column("complaint_images", "uploaded_by")
    op.drop_column("complaint_images", "kind")
    for col in ("reopen_count", "resolved_at", "sla_deadline", "routed_at", "assigned_to", "version"):
        op.drop_column("complaints", col)
    op.drop_table("staff_sessions")
    op.drop_table("staff_users")
