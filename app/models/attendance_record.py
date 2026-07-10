from sqlalchemy import CheckConstraint, Column, Date, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.extensions.database import db
from app.models.mixins import BaseModel, TimestampMixin
from app.utils.constants import AttendanceStatus


class AttendanceRecord(BaseModel, TimestampMixin, db.Model):
    __tablename__ = "attendance_records"

    soldier_id = Column(
        UUID(as_uuid=True),
        ForeignKey("soldiers.id", ondelete="RESTRICT"),
        nullable=False,
    )
    attendance_date = Column(Date, nullable=False)
    status = Column(String(20), nullable=False)
    justification_reason = Column(Text, nullable=True)
    group_id_snapshot = Column(
        UUID(as_uuid=True),
        ForeignKey("groups.id", ondelete="RESTRICT"),
        nullable=False,
    )
    group_name_snapshot = Column(String(100), nullable=False)
    recorded_by_leader_id = Column(
        UUID(as_uuid=True),
        ForeignKey("leaders.id", ondelete="SET NULL"),
        nullable=True,
    )

    soldier = relationship(
        "Soldier", back_populates="attendance_records",
        foreign_keys=[soldier_id],
        lazy="joined",
    )
    group_snapshot = relationship(
        "Group", back_populates="attendance_snapshots",
        foreign_keys=[group_id_snapshot],
        lazy="joined",
    )
    recorded_by_leader = relationship(
        "Leader", back_populates="attendance_records",
        foreign_keys=[recorded_by_leader_id],
        lazy="joined",
    )

    __table_args__ = (
        CheckConstraint(
            f"status IN ('{AttendanceStatus.PRESENT.value}', "
            f"'{AttendanceStatus.ABSENT_UNJUSTIFIED.value}', "
            f"'{AttendanceStatus.ABSENT_JUSTIFIED.value}')",
            name="ck_attendance_status",
        ),
        CheckConstraint(
            "(status = 'absent_justified' AND "
            "justification_reason IS NOT NULL AND "
            "LENGTH(TRIM(justification_reason)) >= 10 AND "
            "LENGTH(TRIM(justification_reason)) <= 500) "
            "OR "
            "(status IN ('present', 'absent_unjustified') AND "
            "justification_reason IS NULL)",
            name="ck_attendance_justification",
        ),
        CheckConstraint(
            "attendance_date <= CURRENT_DATE",
            name="ck_attendance_future_date",
        ),
        db.UniqueConstraint(
            "soldier_id", "attendance_date",
            name="uq_attendance_soldier_date",
        ),
        db.Index("idx_attendance_date_status", "attendance_date", "status"),
        db.Index("idx_attendance_group_date", "group_id_snapshot", "attendance_date"),
        db.Index("idx_attendance_leader_date", "recorded_by_leader_id", "attendance_date"),
        db.Index("idx_attendance_date_soldier", "attendance_date", "soldier_id"),
    )

    def __repr__(self) -> str:
        return f"<AttendanceRecord {self.soldier_id} {self.attendance_date} {self.status}>"
