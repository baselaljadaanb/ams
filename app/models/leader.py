from sqlalchemy import Boolean, CheckConstraint, Column, DateTime, ForeignKey, SmallInteger, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.extensions.database import db
from app.models.mixins import BaseModel, TimestampMixin


class Leader(BaseModel, TimestampMixin, db.Model):
    __tablename__ = "leaders"

    full_name = Column(String(100), nullable=False)
    pin_hash = Column(String(255), nullable=False)
    pin_hash_lookup = Column(String(64), nullable=True, index=True)
    group_id = Column(
        UUID(as_uuid=True),
        ForeignKey("groups.id", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
    )
    is_active = Column(Boolean, nullable=False, default=True, server_default="true")
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    failed_login_attempts = Column(SmallInteger, nullable=False, default=0, server_default="0")
    locked_until = Column(DateTime(timezone=True), nullable=True)

    group = relationship("Group", back_populates="leader", lazy="joined")
    attendance_records = relationship(
        "AttendanceRecord", back_populates="recorded_by_leader", lazy="dynamic",
        foreign_keys="AttendanceRecord.recorded_by_leader_id",
    )

    __table_args__ = (
        CheckConstraint(
            "failed_login_attempts >= 0",
            name="ck_leaders_failed_attempts",
        ),
    )

    def __repr__(self) -> str:
        return f"<Leader {self.full_name}>"
