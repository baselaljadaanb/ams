from __future__ import annotations

import uuid

from app.extensions.database import db
from app.repositories.audit_repository import AuditRepository


class AuditService:
    @staticmethod
    def list_logs(
        action_type: str | None = None,
        entity_type: str | None = None,
        search: str | None = None,
        page: int = 1,
        per_page: int = 25,
    ) -> dict:
        repo = AuditRepository(db.session)

        offset = (page - 1) * per_page
        items, total = repo.list_recent(
            action_type=action_type,
            entity_type=entity_type,
            search=search,
            offset=offset,
            limit=per_page,
        )

        pages = (total + per_page - 1) // per_page if total > 0 else 1

        log_data = []
        for item in items:
            log_data.append({
                "id": item.id,
                "action_type": item.action_type,
                "entity_type": item.entity_type,
                "entity_id": item.entity_id,
                "details": item.details,
                "ip_address": item.ip_address,
                "created_at": item.created_at,
                "administrator_name": item.administrator.full_name if item.administrator else None,
            })

        return {
            "items": log_data,
            "total": total,
            "page": page,
            "pages": pages,
            "per_page": per_page,
        }

    @staticmethod
    def log_action(
        action_type: str,
        entity_type: str,
        entity_id: uuid.UUID | None = None,
        administrator_id: uuid.UUID | None = None,
        details: dict | None = None,
        ip_address: str | None = None,
    ):
        repo = AuditRepository(db.session)
        return repo.log(
            action_type=action_type,
            entity_type=entity_type,
            entity_id=entity_id,
            administrator_id=administrator_id,
            details=details,
            ip_address=ip_address,
        )
