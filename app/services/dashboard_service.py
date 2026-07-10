from __future__ import annotations

import uuid
from datetime import date, timedelta

from sqlalchemy import func

from app.extensions.database import db
from app.models.attendance_record import AttendanceRecord
from app.models.group import Group
from app.models.leader import Leader
from app.models.soldier import Soldier


class DashboardService:
    def get_totals(self) -> dict:
        total_soldiers = db.session.query(func.count(Soldier.id)).filter(
            Soldier.deleted_at.is_(None),
        ).scalar() or 0

        total_groups = db.session.query(func.count(Group.id)).filter(
            Group.deleted_at.is_(None),
        ).scalar() or 0

        total_leaders = db.session.query(func.count(Leader.id)).filter(
            Leader.is_active.is_(True),
        ).scalar() or 0

        return {
            "total_soldiers": total_soldiers,
            "total_groups": total_groups,
            "total_leaders": total_leaders,
        }

    def get_leader_group_status(
        self, group_id: uuid.UUID, target_date: date | None = None,
    ) -> dict:
        today = target_date or date.today()
        total = db.session.query(func.count(Soldier.id)).filter(
            Soldier.group_id == group_id,
            Soldier.deleted_at.is_(None),
        ).scalar() or 0

        recorded = db.session.query(func.count(AttendanceRecord.id)).join(
            Soldier, Soldier.id == AttendanceRecord.soldier_id,
        ).filter(
            Soldier.group_id == group_id,
            Soldier.deleted_at.is_(None),
            AttendanceRecord.attendance_date == today,
        ).scalar() or 0

        group = db.session.get(Group, group_id)
        group_name = group.name if group else "Unknown"

        remaining = max(total - recorded, 0)
        progress = round(recorded / total * 100, 1) if total > 0 else 0.0

        return {
            "group_id": group_id,
            "group_name": group_name,
            "total_soldiers": total,
            "recorded_soldiers": recorded,
            "remaining_soldiers": remaining,
            "progress": progress,
        }

    def get_leader_soldier_status(
        self, group_id: uuid.UUID, target_date: date | None = None,
    ) -> list[dict]:
        today = target_date or date.today()
        soldiers = db.session.query(Soldier).filter(
            Soldier.group_id == group_id,
            Soldier.deleted_at.is_(None),
        ).order_by(Soldier.full_name.asc()).all()

        records = db.session.query(AttendanceRecord).filter(
            AttendanceRecord.attendance_date == today,
            AttendanceRecord.soldier_id.in_([s.id for s in soldiers]),
        ).all()

        record_map = {r.soldier_id: r for r in records}

        result = []
        for s in soldiers:
            record = record_map.get(s.id)
            result.append({
                "soldier_id": s.id,
                "full_name": s.full_name,
                "military_number": s.military_number,
                "status": record.status if record else None,
                "justification": record.justification_reason if record else None,
            })
        return result

    def get_today_summary(self, target_date: date | None = None) -> dict:
        today = target_date or date.today()
        rows = db.session.query(
            AttendanceRecord.status,
            func.count(AttendanceRecord.id),
        ).filter(
            AttendanceRecord.attendance_date == today,
        ).group_by(AttendanceRecord.status).all()

        summary = {"present": 0, "absent_unjustified": 0, "absent_justified": 0}
        for status, count in rows:
            if status in summary:
                summary[status] = count
        summary["total_recorded"] = sum(summary.values())
        return summary

    def get_group_status(
        self, target_date: date | None = None,
    ) -> list[dict]:
        today = target_date or date.today()
        groups = db.session.query(Group).filter(
            Group.deleted_at.is_(None),
        ).order_by(Group.name.asc()).all()

        soldier_counts = {
            row[0]: row[1]
            for row in db.session.query(
                Soldier.group_id,
                func.count(Soldier.id),
            ).filter(
                Soldier.deleted_at.is_(None),
            ).group_by(Soldier.group_id).all()
        }

        recorded_counts = {
            row[0]: row[1]
            for row in db.session.query(
                AttendanceRecord.group_id_snapshot,
                func.count(AttendanceRecord.id),
            ).filter(
                AttendanceRecord.attendance_date == today,
            ).group_by(AttendanceRecord.group_id_snapshot).all()
        }

        result = []
        for g in groups:
            soldiers = soldier_counts.get(g.id, 0)
            recorded = recorded_counts.get(g.id, 0)
            remaining = soldiers - recorded
            is_complete = soldiers > 0 and remaining == 0
            result.append({
                "group_id": g.id,
                "group_name": g.name,
                "soldiers": soldiers,
                "recorded": recorded,
                "remaining": max(remaining, 0),
                "is_complete": is_complete,
            })

        result.sort(key=lambda x: (not x["is_complete"], x["group_name"]))
        return result

    def get_weekly_trend(self, days: int = 7) -> list[dict]:
        today = date.today()
        start = today - timedelta(days=days - 1)

        rows = db.session.query(
            AttendanceRecord.attendance_date,
            AttendanceRecord.status,
            func.count(AttendanceRecord.id),
        ).filter(
            AttendanceRecord.attendance_date.between(start, today),
        ).group_by(
            AttendanceRecord.attendance_date,
            AttendanceRecord.status,
        ).order_by(AttendanceRecord.attendance_date.asc()).all()

        date_map: dict[date, dict] = {}
        for row_date, status, count in rows:
            if row_date not in date_map:
                date_map[row_date] = {
                    "date": row_date.isoformat(),
                    "present": 0,
                    "absent_unjustified": 0,
                    "absent_justified": 0,
                }
            if status in date_map[row_date]:
                date_map[row_date][status] = count

        result = []
        current = start
        while current <= today:
            if current in date_map:
                result.append(date_map[current])
            else:
                result.append({
                    "date": current.isoformat(),
                    "present": 0,
                    "absent_unjustified": 0,
                    "absent_justified": 0,
                })
            current += timedelta(days=1)

        return result
