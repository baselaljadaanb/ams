from __future__ import annotations

from datetime import date, timedelta

from flask_login import current_user

from app.services.group_service import GroupService
from app.services.statistics_service import StatisticsService


class StatisticsController:
    def __init__(self) -> None:
        self._service = StatisticsService()
        self._group_service = GroupService()

    def index(self, date_from: date | None = None, date_to: date | None = None, group_id: str | None = None) -> dict:
        today = date.today()
        resolved_date_to = date_to or today
        resolved_date_from = date_from or (today - timedelta(days=29))

        if current_user.is_admin:
            return self._admin_statistics(resolved_date_from, resolved_date_to, group_id)
        return self._leader_statistics(resolved_date_from, resolved_date_to)

    def _admin_statistics(
        self,
        date_from: date,
        date_to: date,
        group_id: str | None = None,
    ) -> dict:
        import uuid as _uuid

        resolved_group_id = None
        if group_id:
            try:
                resolved_group_id = _uuid.UUID(group_id)
            except (ValueError, TypeError):
                resolved_group_id = None

        try:
            summary = self._service.get_summary(date_from, date_to, resolved_group_id)
        except Exception:
            summary = {}
        try:
            daily_breakdown = self._service.get_daily_breakdown(date_from, date_to, resolved_group_id)
        except Exception:
            daily_breakdown = []
        try:
            group_comparison = self._service.get_group_comparison(date_from, date_to)
        except Exception:
            group_comparison = []
        try:
            groups = self._group_service.list_all_basic()
        except Exception:
            groups = []

        return {
            "role": "admin",
            "date_from": date_from.isoformat(),
            "date_to": date_to.isoformat(),
            "selected_group_id": group_id or "",
            "groups": groups,
            **summary,
            "daily_breakdown": daily_breakdown,
            "group_comparison": group_comparison,
        }

    def _leader_statistics(
        self,
        date_from: date,
        date_to: date,
    ) -> dict:
        group_id = getattr(current_user, "group_id", None)
        group_name = "N/A"

        if group_id:
            try:
                group_obj = self._group_service.get_by_id(group_id)
                group_name = group_obj.name if group_obj else "N/A"
            except Exception:
                group_name = "N/A"

        try:
            summary = self._service.get_summary(date_from, date_to, group_id)
        except Exception:
            summary = {}
        try:
            daily_breakdown = self._service.get_daily_breakdown(date_from, date_to, group_id)
        except Exception:
            daily_breakdown = []

        return {
            "role": "leader",
            "date_from": date_from.isoformat(),
            "date_to": date_to.isoformat(),
            "group_id": group_id,
            "group_name": group_name,
            "group_comparison": [],
            **summary,
            "daily_breakdown": daily_breakdown,
        }
