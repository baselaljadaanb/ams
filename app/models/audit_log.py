from sqlalchemy import Column, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.extensions.database import db
from app.models.mixins import BaseModel


class AuditLog(BaseModel, db.Model):
    __tablename__ = "audit_logs"

    administrator_id = Column(
        UUID(as_uuid=True),
        ForeignKey("administrators.id", ondelete="SET NULL"),
        nullable=True,
    )
    action_type = Column(String(50), nullable=False)
    entity_type = Column(String(50), nullable=False)
    entity_id = Column(UUID(as_uuid=True), nullable=True)
    details = Column(JSONB, nullable=True)
    ip_address = Column(String(45), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=db.func.now(),
    )

    administrator = relationship("Administrator", back_populates="audit_logs", lazy="joined")

    __table_args__ = (
        Index("idx_audit_created_at", created_at.desc()),
        Index("idx_audit_action_type", "action_type", created_at.desc()),
        Index("idx_audit_entity", "entity_type", "entity_id", created_at.desc()),
        Index("idx_audit_administrator", "administrator_id", created_at.desc()),
    )

    def __repr__(self) -> str:
        return f"<AuditLog {self.action_type} {self.entity_type}>"
