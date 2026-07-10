from sqlalchemy import Column, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.extensions.database import db
from app.models.mixins import BaseModel, SoftDeleteMixin, TimestampMixin


class Soldier(BaseModel, TimestampMixin, SoftDeleteMixin, db.Model):
    __tablename__ = "soldiers"

    military_number = Column(String(50), nullable=False, unique=True)
    full_name = Column(String(200), nullable=False)
    battalion = Column(String(100), nullable=False)
    company = Column(String(100), nullable=False)
    group_id = Column(
        UUID(as_uuid=True),
        ForeignKey("groups.id", ondelete="RESTRICT"),
        nullable=False,
    )

    group = relationship("Group", back_populates="soldiers", lazy="joined")
    attendance_records = relationship(
        "AttendanceRecord", back_populates="soldier", lazy="dynamic",
        foreign_keys="AttendanceRecord.soldier_id",
    )

    def __repr__(self) -> str:
        return f"<Soldier {self.military_number}: {self.full_name}>"
