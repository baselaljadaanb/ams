"""add pin_hash_lookup, make recorded_by_leader_id nullable, add FK ondelete, add indexes

Revision ID: 0002
Revises: 0001
Create Date: 2026-07-10 10:00:01.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("leaders", sa.Column("pin_hash_lookup", sa.String(64), nullable=True))
    op.create_index("ix_leaders_pin_hash_lookup", "leaders", ["pin_hash_lookup"])

    op.alter_column("attendance_records", "recorded_by_leader_id", nullable=True)

    op.drop_constraint("fk_leaders_group_id_groups", "leaders", type_="foreignkey")
    op.create_foreign_key(
        "fk_leaders_group_id_groups", "leaders", "groups",
        ["group_id"], ["id"], ondelete="RESTRICT",
    )

    op.drop_constraint("fk_soldiers_group_id_groups", "soldiers", type_="foreignkey")
    op.create_foreign_key(
        "fk_soldiers_group_id_groups", "soldiers", "groups",
        ["group_id"], ["id"], ondelete="RESTRICT",
    )

    op.drop_constraint("fk_attendance_records_soldier_id_soldiers", "attendance_records", type_="foreignkey")
    op.create_foreign_key(
        "fk_attendance_records_soldier_id_soldiers", "attendance_records", "soldiers",
        ["soldier_id"], ["id"], ondelete="RESTRICT",
    )

    op.drop_constraint("fk_attendance_records_group_id_snapshot_groups", "attendance_records", type_="foreignkey")
    op.create_foreign_key(
        "fk_attendance_records_group_id_snapshot_groups", "attendance_records", "groups",
        ["group_id_snapshot"], ["id"], ondelete="RESTRICT",
    )

    op.drop_constraint("fk_attendance_records_recorded_by_leader_id_leaders", "attendance_records", type_="foreignkey")
    op.create_foreign_key(
        "fk_attendance_records_recorded_by_leader_id_leaders", "attendance_records", "leaders",
        ["recorded_by_leader_id"], ["id"], ondelete="SET NULL",
    )

    op.create_index("ix_leaders_is_active", "leaders", ["is_active"])
    op.create_index("ix_groups_deleted_at", "groups", ["deleted_at"])
    op.create_index("ix_soldiers_battalion", "soldiers", ["battalion"])
    op.create_index("ix_soldiers_company", "soldiers", ["company"])
    op.create_index("ix_soldiers_deleted_at", "soldiers", ["deleted_at"])
    op.create_index("ix_soldiers_group_deleted", "soldiers", ["group_id", "deleted_at"])
    op.create_index("ix_administrators_is_active", "administrators", ["is_active"])


def downgrade() -> None:
    op.drop_index("ix_administrators_is_active", table_name="administrators")
    op.drop_index("ix_soldiers_group_deleted", table_name="soldiers")
    op.drop_index("ix_soldiers_deleted_at", table_name="soldiers")
    op.drop_index("ix_soldiers_company", table_name="soldiers")
    op.drop_index("ix_soldiers_battalion", table_name="soldiers")
    op.drop_index("ix_groups_deleted_at", table_name="groups")
    op.drop_index("ix_leaders_is_active", table_name="leaders")

    op.drop_constraint("fk_attendance_records_recorded_by_leader_id_leaders", "attendance_records", type_="foreignkey")
    op.create_foreign_key(
        "fk_attendance_records_recorded_by_leader_id_leaders", "attendance_records", "leaders",
        ["recorded_by_leader_id"], ["id"],
    )

    op.drop_constraint("fk_attendance_records_group_id_snapshot_groups", "attendance_records", type_="foreignkey")
    op.create_foreign_key(
        "fk_attendance_records_group_id_snapshot_groups", "attendance_records", "groups",
        ["group_id_snapshot"], ["id"],
    )

    op.drop_constraint("fk_attendance_records_soldier_id_soldiers", "attendance_records", type_="foreignkey")
    op.create_foreign_key(
        "fk_attendance_records_soldier_id_soldiers", "attendance_records", "soldiers",
        ["soldier_id"], ["id"],
    )

    op.drop_constraint("fk_soldiers_group_id_groups", "soldiers", type_="foreignkey")
    op.create_foreign_key(
        "fk_soldiers_group_id_groups", "soldiers", "groups",
        ["group_id"], ["id"],
    )

    op.drop_constraint("fk_leaders_group_id_groups", "leaders", type_="foreignkey")
    op.create_foreign_key(
        "fk_leaders_group_id_groups", "leaders", "groups",
        ["group_id"], ["id"],
    )

    op.alter_column("attendance_records", "recorded_by_leader_id", nullable=False)

    op.drop_index("ix_leaders_pin_hash_lookup", table_name="leaders")
    op.drop_column("leaders", "pin_hash_lookup")
