from __future__ import annotations

import uuid
from datetime import datetime, timezone


class AuditLogger:
    def __init__(self, audit_repository):
        self._audit_repository = audit_repository

    def log(
        self,
        administrator_id: uuid.UUID,
        action_type: str,
        entity_type: str,
        entity_id: uuid.UUID | None = None,
        details: dict | None = None,
        ip_address: str | None = None,
    ) -> None:
        self._audit_repository.create(
            administrator_id=administrator_id,
            action_type=action_type,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details or {},
            ip_address=ip_address,
            created_at=datetime.now(timezone.utc),
        )
