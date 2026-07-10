"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-07-10 10:00:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB


revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "administrators",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=200), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_administrators")),
        sa.UniqueConstraint("email", name=op.f("uq_administrators_email")),
    )
    op.create_index("ix_administrators_email", "administrators", ["email"], unique=True)

    op.create_table(
        "groups",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_groups")),
        sa.UniqueConstraint("name", name=op.f("uq_groups_name")),
    )
    op.create_index("ix_groups_name", "groups", ["name"], unique=True)

    op.create_table(
        "leaders",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("full_name", sa.String(length=100), nullable=False),
        sa.Column("pin_hash", sa.String(length=255), nullable=False),
        sa.Column("group_id", sa.Uuid(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("failed_login_attempts", sa.SmallInteger(), server_default=sa.text("0"), nullable=False),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_leaders")),
        sa.UniqueConstraint("group_id", name=op.f("uq_leaders_group_id")),
        sa.CheckConstraint("failed_login_attempts >= 0", name="ck_leaders_failed_attempts"),
        sa.ForeignKeyConstraint(["group_id"], ["groups.id"], name=op.f("fk_leaders_group_id_groups")),
    )

    op.create_table(
        "login_attempts",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("identifier", sa.String(length=255), nullable=False),
        sa.Column("attempt_type", sa.String(length=20), nullable=False),
        sa.Column("success", sa.Boolean(), nullable=False),
        sa.Column("ip_address", sa.String(length=45), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_login_attempts")),
        sa.CheckConstraint("attempt_type IN ('admin', 'leader')", name="ck_login_attempts_type"),
    )
    op.create_index("idx_login_attempts_lookup", "login_attempts", ["identifier", sa.text("created_at DESC")])

    op.create_table(
        "soldiers",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("military_number", sa.String(length=50), nullable=False),
        sa.Column("full_name", sa.String(length=200), nullable=False),
        sa.Column("battalion", sa.String(length=100), nullable=False),
        sa.Column("company", sa.String(length=100), nullable=False),
        sa.Column("group_id", sa.Uuid(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_soldiers")),
        sa.UniqueConstraint("military_number", name=op.f("uq_soldiers_military_number")),
        sa.ForeignKeyConstraint(["group_id"], ["groups.id"], name=op.f("fk_soldiers_group_id_groups")),
    )
    op.create_index("ix_soldiers_military_number", "soldiers", ["military_number"], unique=True)
    op.create_index("ix_soldiers_group_id", "soldiers", ["group_id"])

    op.create_table(
        "attendance_records",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("soldier_id", sa.Uuid(), nullable=False),
        sa.Column("attendance_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("justification_reason", sa.Text(), nullable=True),
        sa.Column("group_id_snapshot", sa.Uuid(), nullable=False),
        sa.Column("group_name_snapshot", sa.String(length=100), nullable=False),
        sa.Column("recorded_by_leader_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_attendance_records")),
        sa.UniqueConstraint("soldier_id", "attendance_date", name="uq_attendance_soldier_date"),
        sa.CheckConstraint(
            "status IN ('present', 'absent_unjustified', 'absent_justified')",
            name="ck_attendance_status",
        ),
        sa.CheckConstraint(
            "(status = 'absent_justified' AND "
            "justification_reason IS NOT NULL AND "
            "LENGTH(TRIM(justification_reason)) >= 10 AND "
            "LENGTH(TRIM(justification_reason)) <= 500) "
            "OR "
            "(status IN ('present', 'absent_unjustified') AND "
            "justification_reason IS NULL)",
            name="ck_attendance_justification",
        ),
        sa.CheckConstraint(
            "attendance_date <= CURRENT_DATE",
            name="ck_attendance_future_date",
        ),
        sa.ForeignKeyConstraint(["group_id_snapshot"], ["groups.id"], name=op.f("fk_attendance_records_group_id_snapshot_groups")),
        sa.ForeignKeyConstraint(["recorded_by_leader_id"], ["leaders.id"], name=op.f("fk_attendance_records_recorded_by_leader_id_leaders")),
        sa.ForeignKeyConstraint(["soldier_id"], ["soldiers.id"], name=op.f("fk_attendance_records_soldier_id_soldiers")),
    )
    op.create_index("idx_attendance_date_status", "attendance_records", ["attendance_date", "status"])
    op.create_index("idx_attendance_group_date", "attendance_records", ["group_id_snapshot", "attendance_date"])
    op.create_index("idx_attendance_leader_date", "attendance_records", ["recorded_by_leader_id", "attendance_date"])
    op.create_index("idx_attendance_date_soldier", "attendance_records", ["attendance_date", "soldier_id"])

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("administrator_id", sa.Uuid(), nullable=True),
        sa.Column("action_type", sa.String(length=50), nullable=False),
        sa.Column("entity_type", sa.String(length=50), nullable=False),
        sa.Column("entity_id", sa.Uuid(), nullable=True),
        sa.Column("details", JSONB(), nullable=True),
        sa.Column("ip_address", sa.String(length=45), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_logs")),
        sa.ForeignKeyConstraint(
            ["administrator_id"], ["administrators.id"],
            name=op.f("fk_audit_logs_administrator_id_administrators"),
            ondelete="SET NULL",
        ),
    )
    op.create_index("idx_audit_created_at", "audit_logs", [sa.text("created_at DESC")])
    op.create_index("idx_audit_action_type", "audit_logs", ["action_type", sa.text("created_at DESC")])
    op.create_index("idx_audit_entity", "audit_logs", ["entity_type", "entity_id", sa.text("created_at DESC")])
    op.create_index("idx_audit_administrator", "audit_logs", ["administrator_id", sa.text("created_at DESC")])


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("attendance_records")
    op.drop_table("soldiers")
    op.drop_table("login_attempts")
    op.drop_table("leaders")
    op.drop_table("groups")
    op.drop_table("administrators")
