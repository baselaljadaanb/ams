from sqlalchemy import Boolean, CheckConstraint, Column, DateTime, Index, String

from app.extensions.database import db
from app.models.mixins import BaseModel


class LoginAttempt(BaseModel, db.Model):
    __tablename__ = "login_attempts"

    identifier = Column(String(255), nullable=False)
    attempt_type = Column(String(20), nullable=False)
    success = Column(Boolean, nullable=False)
    ip_address = Column(String(45), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=db.func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "attempt_type IN ('admin', 'leader')",
            name="ck_login_attempts_type",
        ),
        Index("idx_login_attempts_lookup", "identifier", created_at.desc()),
    )

    def __repr__(self) -> str:
        return f"<LoginAttempt {self.identifier} {self.attempt_type}>"
