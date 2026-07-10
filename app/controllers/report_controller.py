from __future__ import annotations

import uuid
from datetime import date

from flask_login import current_user

from app.services.group_service import GroupService
from app.services.report_service import ReportService
from app.services.soldier_service import SoldierService


class ReportController:
    def __init__(self) -> None:
        self._report_service = ReportService()
        self._group_service = GroupService()
        self._soldier_service = SoldierService()

    def daily(
        self,
        report_date: date | None = None,
        group_id: str | None = None,
    ) -> dict:
        today = date.today()
        resolved_date = report_date or today
        resolved_group_id = self._resolve_group_id(group_id)

        if not current_user.is_admin:
            leader_group_id = getattr(current_user, "group_id", None)
            if leader_group_id:
                resolved_group_id = leader_group_id

        try:
            report = self._report_service.get_daily_report(
                report_date=resolved_date,
                group_id=resolved_group_id,
            )
        except Exception:
            report = {"date": resolved_date.isoformat(), "total_soldiers": 0, "present": 0, "absent_justified": 0, "absent_unjustified": 0, "records": []}

        try:
            groups = self._group_service.list_all_basic() if current_user.is_admin else []
        except Exception:
            groups = []

        group_name = "N/A"
        if not current_user.is_admin and resolved_group_id:
            try:
                grp = self._group_service.get_by_id(resolved_group_id)
                group_name = grp.name if grp else "N/A"
            except Exception:
                pass

        return {
            "role": "admin" if current_user.is_admin else "leader",
            "date": report["date"],
            "total_soldiers": report["total_soldiers"],
            "present": report["present"],
            "absent_justified": report["absent_justified"],
            "absent_unjustified": report["absent_unjustified"],
            "records": report["records"],
            "groups": groups,
            "selected_group_id": group_id or "",
            "group_name": group_name,
        }

    def historical(
        self,
        date_from: date | None = None,
        date_to: date | None = None,
        group_id: str | None = None,
        status_filter: str | None = None,
        search: str | None = None,
        page: int = 1,
        per_page: int = 50,
    ) -> dict:
        resolved_group_id = self._resolve_group_id(group_id)

        if not current_user.is_admin:
            leader_group_id = getattr(current_user, "group_id", None)
            if leader_group_id:
                resolved_group_id = leader_group_id

        try:
            result = self._report_service.get_historical_report(
                date_from=date_from,
                date_to=date_to,
                group_id=resolved_group_id,
                status_filter=status_filter,
                search=search,
                page=page,
                per_page=per_page,
            )
        except Exception:
            result = {"records": [], "total": 0, "page": 1, "per_page": per_page, "pages": 1}

        groups = []
        if current_user.is_admin:
            try:
                groups = self._group_service.list_all_basic()
            except Exception:
                groups = []

        return {
            "role": "admin" if current_user.is_admin else "leader",
            "records": result["records"],
            "total": result["total"],
            "page": result["page"],
            "per_page": result["per_page"],
            "pages": result["pages"],
            "date_from": date_from.isoformat() if date_from else "",
            "date_to": date_to.isoformat() if date_to else "",
            "selected_group_id": group_id or "",
            "selected_status": status_filter or "",
            "search": search or "",
            "groups": groups,
        }

    def groups(
        self,
        date_from: date | None = None,
        date_to: date | None = None,
        group_id: str | None = None,
    ) -> dict:
        today = date.today()
        resolved_date_from = date_from or today
        resolved_date_to = date_to or today

        try:
            all_groups = self._group_service.list_all_basic()
        except Exception:
            all_groups = []

        if group_id:
            try:
                gid = uuid.UUID(group_id)
                all_groups = [g for g in all_groups if g["id"] == gid]
            except (ValueError, TypeError):
                pass

        group_reports = []
        for g in all_groups:
            try:
                report = self._report_service.get_group_report(
                    group_id=g["id"],
                    date_from=resolved_date_from,
                    date_to=resolved_date_to,
                )
                total = report["total_soldiers"]
                breakdown = report["daily_breakdown"]
                present = sum(d.get("present", 0) for d in breakdown)
                absent_justified = sum(d.get("absent_justified", 0) for d in breakdown)
                absent_unjustified = sum(d.get("absent_unjustified", 0) for d in breakdown)
                total_recorded = present + absent_justified + absent_unjustified
                attendance_pct = round(present / total_recorded * 100, 1) if total_recorded > 0 else 0.0
                group_reports.append({
                    "group_id": g["id"],
                    "group_name": report["group_name"],
                    "total_soldiers": total,
                    "present": present,
                    "absent_justified": absent_justified,
                    "absent_unjustified": absent_unjustified,
                    "attendance_pct": attendance_pct,
                })
            except Exception:
                group_reports.append({
                    "group_id": g["id"],
                    "group_name": g["name"],
                    "total_soldiers": 0,
                    "present": 0,
                    "absent_justified": 0,
                    "absent_unjustified": 0,
                    "attendance_pct": 0.0,
                })

        try:
            groups_list = self._group_service.list_all_basic()
        except Exception:
            groups_list = []

        return {
            "role": "admin",
            "group_reports": group_reports,
            "date_from": resolved_date_from.isoformat(),
            "date_to": resolved_date_to.isoformat(),
            "groups": groups_list,
            "selected_group_id": group_id or "",
        }

    def soldiers(
        self,
        search: str | None = None,
        group_id: str | None = None,
        page: int = 1,
        per_page: int = 25,
    ) -> dict:
        resolved_group_id = self._resolve_group_id(group_id)

        try:
            result = self._soldier_service.list_all(
                search=search,
                group_id=resolved_group_id,
                page=page,
                per_page=per_page,
            )
        except Exception:
            result = {"soldiers": [], "total": 0, "page": 1, "per_page": per_page, "pages": 1}

        soldier_ids = [s["id"] for s in result["soldiers"]]

        try:
            stats = self._soldier_service.get_attendance_statistics(soldier_ids)
        except Exception:
            stats = {}

        soldier_stats = []
        for s in result["soldiers"]:
            sid = s["id"]
            s_stats = stats.get(sid, {"present": 0, "absent": 0})
            total_recorded = s_stats["present"] + s_stats["absent"]
            attendance_pct = round(s_stats["present"] / total_recorded * 100, 1) if total_recorded > 0 else 0.0
            soldier_stats.append({
                **s,
                "total_present": s_stats["present"],
                "total_absent": s_stats["absent"],
                "attendance_pct": attendance_pct,
            })

        try:
            groups_list = self._group_service.list_all_basic()
        except Exception:
            groups_list = []

        return {
            "role": "admin",
            "soldiers": soldier_stats,
            "total": result["total"],
            "page": result["page"],
            "per_page": result["per_page"],
            "pages": result["pages"],
            "search": search or "",
            "selected_group_id": group_id or "",
            "groups": groups_list,
        }

    @staticmethod
    def _resolve_group_id(group_id: str | None) -> uuid.UUID | None:
        if not group_id:
            return None
        try:
            return uuid.UUID(group_id)
        except (ValueError, TypeError):
            return None
