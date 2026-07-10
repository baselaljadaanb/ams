from sqlalchemy import Boolean, Column, DateTime, String, Text
from sqlalchemy.orm import relationship

from app.extensions.database import db
from app.models.mixins import BaseModel, SoftDeleteMixin, TimestampMixin


class Group(BaseModel, TimestampMixin, SoftDeleteMixin, db.Model):
    __tablename__ = "groups"

    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text, nullable=True)

    leader = relationship("Leader", back_populates="group", uselist=False, lazy="joined")
    soldiers = relationship(
        "Soldier", back_populates="group", lazy="dynamic",
        primaryjoin="and_(Soldier.group_id == Group.id, Soldier.deleted_at.is_(None))",
    )
    attendance_snapshots = relationship(
        "AttendanceRecord", back_populates="group_snapshot", lazy="dynamic",
        foreign_keys="AttendanceRecord.group_id_snapshot",
    )

    def __repr__(self) -> str:
        return f"<Group {self.name}>"
