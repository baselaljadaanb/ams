from __future__ import annotations

from datetime import date

from flask_login import current_user

from app.services.dashboard_service import DashboardService


class DashboardController:
    def __init__(self) -> None:
        self._service = DashboardService()

    def index(self) -> dict:
        if current_user.is_admin:
            return self._admin_dashboard()
        return self._leader_dashboard()

    def _admin_dashboard(self) -> dict:
        today = date.today()
        try:
            totals = self._service.get_totals()
            today_summary = self._service.get_today_summary(today)
            groups = self._service.get_group_status(today)
            weekly_trend = self._service.get_weekly_trend(7)
        except Exception:
            totals = {}
            today_summary = {}
            groups = []
            weekly_trend = []

        completed = [g for g in groups if g["is_complete"]]
        pending = [g for g in groups if not g["is_complete"]]

        return {
            "role": "admin",
            **totals,
            **today_summary,
            "groups": groups,
            "completed_groups": completed,
            "pending_groups": pending,
            "completed_count": len(completed),
            "pending_count": len(pending),
            "weekly_trend": weekly_trend,
        }

    def _leader_dashboard(self) -> dict:
        today = date.today()
        group_id = current_user.group_id

        if not group_id:
            return {
                "role": "leader",
                "group_name": "N/A",
                "total_soldiers": 0,
                "recorded_soldiers": 0,
                "remaining_soldiers": 0,
                "progress": 0.0,
                "soldiers": [],
                "error": "No group assigned.",
            }

        try:
            group_status = self._service.get_leader_group_status(group_id, today)
            soldiers = self._service.get_leader_soldier_status(group_id, today)
        except Exception:
            group_status = {}
            soldiers = []

        return {
            "role": "leader",
            **group_status,
            "soldiers": soldiers,
        }
