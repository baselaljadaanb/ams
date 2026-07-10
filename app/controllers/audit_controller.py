from __future__ import annotations

from flask import request

from app.services.audit_service import AuditService


class AuditController:
    def __init__(self) -> None:
        self.service = AuditService()

    def list_logs(self) -> dict:
        action_type = request.args.get("action_type", "").strip() or None
        entity_type = request.args.get("entity_type", "").strip() or None
        search = request.args.get("search", "").strip() or None
        page = request.args.get("page", 1, type=int)

        try:
            result = self.service.list_logs(
                action_type=action_type,
                entity_type=entity_type,
                search=search,
                page=page,
            )
        except Exception:
            result = {"items": [], "total": 0, "page": 1, "pages": 1, "per_page": 25}

        return {
            "items": result["items"],
            "total": result["total"],
            "page": result["page"],
            "pages": result["pages"],
            "per_page": result["per_page"],
            "action_type": action_type,
            "entity_type": entity_type,
            "search": search or "",
        }
