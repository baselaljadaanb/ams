from sqlalchemy import Boolean, Column, DateTime, String
from sqlalchemy.orm import relationship

from app.extensions.database import db
from app.models.mixins import BaseModel, TimestampMixin


class Administrator(BaseModel, TimestampMixin, db.Model):
    __tablename__ = "administrators"

    email = Column(String(255), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(200), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True, server_default="true")
    last_login_at = Column(DateTime(timezone=True), nullable=True)

    audit_logs = relationship("AuditLog", back_populates="administrator", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Administrator {self.email}>"
