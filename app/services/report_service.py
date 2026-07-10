from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import func

from app.extensions.database import db
from app.models.attendance_record import AttendanceRecord
from app.models.group import Group
from app.models.soldier import Soldier
from app.services.attendance_service import AttendanceService
from app.services.dashboard_service import DashboardService
from app.services.group_service import GroupService
from app.services.soldier_service import SoldierService
from app.utils.constants import AttendanceStatus


class ReportService:
    def __init__(self) -> None:
        self._attendance_service = AttendanceService()
        self._dashboard_service = DashboardService()
        self._group_service = GroupService()
        self._soldier_service = SoldierService()

    def get_daily_report(
        self,
        report_date: date | None = None,
        group_id: uuid.UUID | None = None,
    ) -> dict:
        target_date = report_date or date.today()

        result = self._attendance_service.get_history(
            date_from=target_date,
            date_to=target_date,
            group_id=group_id,
            page=1,
            per_page=50,
        )

        total_soldiers = 0
        if group_id:
            total_soldiers = db.session.query(func.count(Soldier.id)).filter(
                Soldier.group_id == group_id,
                Soldier.deleted_at.is_(None),
            ).scalar() or 0
        else:
            total_soldiers = db.session.query(func.count(Soldier.id)).filter(
                Soldier.deleted_at.is_(None),
            ).scalar() or 0

        present = sum(1 for r in result["records"] if r["status"] == AttendanceStatus.PRESENT.value)
        absent_justified = sum(
            1 for r in result["records"] if r["status"] == AttendanceStatus.ABSENT_JUSTIFIED.value
        )
        absent_unjustified = sum(
            1 for r in result["records"] if r["status"] == AttendanceStatus.ABSENT_UNJUSTIFIED.value
        )

        return {
            "date": target_date.isoformat(),
            "total_soldiers": total_soldiers,
            "present": present,
            "absent_justified": absent_justified,
            "absent_unjustified": absent_unjustified,
            "records": result["records"],
        }

    def get_group_report(
        self,
        group_id: uuid.UUID,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> dict:
        today = date.today()
        resolved_date_from = date_from or today
        resolved_date_to = date_to or today

        group = db.session.get(Group, group_id)
        group_name = group.name if group else "Unknown"

        total_soldiers = db.session.query(func.count(Soldier.id)).filter(
            Soldier.group_id == group_id,
            Soldier.deleted_at.is_(None),
        ).scalar() or 0

        summary = self._attendance_service.get_group_summary(
            group_id=group_id,
            date_from=resolved_date_from,
            date_to=resolved_date_to,
        )

        return {
            "group_name": group_name,
            "group_id": group_id,
            "total_soldiers": total_soldiers,
            "date_from": resolved_date_from.isoformat(),
            "date_to": resolved_date_to.isoformat(),
            "daily_breakdown": summary,
        }

    def get_soldier_report(
        self,
        soldier_id: uuid.UUID,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> dict:
        soldier = db.session.get(Soldier, soldier_id)
        if not soldier:
            return {
                "soldier_name": "Unknown",
                "military_number": "N/A",
                "group_name": "N/A",
                "records": [],
                "date_from": "",
                "date_to": "",
            }

        group = db.session.get(Group, soldier.group_id)
        group_name = group.name if group else "Unknown"

        result = self._attendance_service.get_history(
            date_from=date_from,
            date_to=date_to,
            soldier_id=soldier_id,
            page=1,
            per_page=50,
        )

        return {
            "soldier_name": soldier.full_name,
            "military_number": soldier.military_number,
            "group_name": group_name,
            "soldier_id": soldier_id,
            "records": result["records"],
            "date_from": date_from.isoformat() if date_from else "",
            "date_to": date_to.isoformat() if date_to else "",
        }

    def get_historical_report(
        self,
        date_from: date | None = None,
        date_to: date | None = None,
        group_id: uuid.UUID | None = None,
        status_filter: str | None = None,
        search: str | None = None,
        page: int = 1,
        per_page: int = 50,
    ) -> dict:
        return self._attendance_service.get_history(
            date_from=date_from,
            date_to=date_to,
            group_id=group_id,
            status_filter=status_filter,
            page=page,
            per_page=per_page,
        )
