from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import String as SAText, cast, func

from app.models.audit_log import AuditLog
from app.repositories.base_repository import BaseRepository


class AuditRepository(BaseRepository[AuditLog]):
    def __init__(self, session):
        super().__init__(session, AuditLog)

    def log(
        self,
        action_type: str,
        entity_type: str,
        entity_id: uuid.UUID | None = None,
        administrator_id: uuid.UUID | None = None,
        details: dict | None = None,
        ip_address: str | None = None,
    ) -> AuditLog:
        return self.create(
            action_type=action_type,
            entity_type=entity_type,
            entity_id=entity_id,
            administrator_id=administrator_id,
            details=details or {},
            ip_address=ip_address,
        )

    def list_by_entity(
        self,
        entity_type: str,
        entity_id: uuid.UUID,
        offset: int = 0,
        limit: int = 50,
    ) -> list[AuditLog]:
        return self.session.query(AuditLog).filter(
            AuditLog.entity_type == entity_type,
            AuditLog.entity_id == entity_id,
        ).order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()

    def list_by_administrator(
        self,
        admin_id: uuid.UUID,
        offset: int = 0,
        limit: int = 50,
    ) -> list[AuditLog]:
        return self.session.query(AuditLog).filter(
            AuditLog.administrator_id == admin_id,
        ).order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()

    def list_recent(
        self,
        action_type: str | None = None,
        entity_type: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        search: str | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> tuple[list[AuditLog], int]:
        q = self.session.query(AuditLog)

        if action_type:
            q = q.filter(AuditLog.action_type == action_type)
        if entity_type:
            q = q.filter(AuditLog.entity_type == entity_type)
        if date_from:
            q = q.filter(AuditLog.created_at >= date_from)
        if date_to:
            q = q.filter(AuditLog.created_at <= date_to)
        if search:
            pattern = f"%{search}%"
            q = q.filter(cast(AuditLog.details, SAText).ilike(pattern))

        total = q.count()
        items = q.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()
        return items, total
