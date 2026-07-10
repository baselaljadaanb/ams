from __future__ import annotations

import uuid
from datetime import date, timedelta

from sqlalchemy import func

from app.extensions.database import db
from app.models.attendance_record import AttendanceRecord
from app.models.group import Group
from app.models.soldier import Soldier
from app.services.attendance_service import AttendanceService


class StatisticsService:
    def __init__(self) -> None:
        self._attendance_service = AttendanceService()

    def get_summary(
        self,
        date_from: date,
        date_to: date,
        group_id: uuid.UUID | None = None,
    ) -> dict:
        total_soldiers = self._count_soldiers(group_id)
        stats = self._attendance_service.get_statistics(date_from, date_to, group_id)
        total_days = (date_to - date_from).days + 1
        total_recorded = stats["total"]
        present = stats["present"]
        absent_justified = stats["absent_justified"]
        absent_unjustified = stats["absent_unjustified"]

        attendance_percentage = (
            round(total_recorded / (total_soldiers * total_days) * 100, 1)
            if total_soldiers > 0 and total_days > 0
            else 0.0
        )
        present_percentage = (
            round(present / total_recorded * 100, 1)
            if total_recorded > 0
            else 0.0
        )

        return {
            "total_soldiers": total_soldiers,
            "total_recorded": total_recorded,
            "present": present,
            "absent_justified": absent_justified,
            "absent_unjustified": absent_unjustified,
            "attendance_percentage": attendance_percentage,
            "present_percentage": present_percentage,
        }

    def get_daily_breakdown(
        self,
        date_from: date,
        date_to: date,
        group_id: uuid.UUID | None = None,
    ) -> list[dict]:
        if group_id:
            breakdown = self._attendance_service.get_group_summary(
                group_id, date_from, date_to,
            )
            current = date_from
            date_map = {entry["date"]: entry for entry in breakdown}
            result = []
            while current <= date_to:
                key = current.isoformat()
                if key in date_map:
                    result.append(date_map[key])
                else:
                    result.append({
                        "date": key,
                        "present": 0,
                        "absent_unjustified": 0,
                        "absent_justified": 0,
                        "total": 0,
                    })
                current += timedelta(days=1)
            return result

        rows = db.session.query(
            AttendanceRecord.attendance_date,
            AttendanceRecord.status,
            func.count(AttendanceRecord.id),
        ).filter(
            AttendanceRecord.attendance_date.between(date_from, date_to),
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
                    "total": 0,
                }
            if status in date_map[row_date]:
                date_map[row_date][status] = count
                date_map[row_date]["total"] += count

        result = []
        current = date_from
        while current <= date_to:
            if current in date_map:
                result.append(date_map[current])
            else:
                result.append({
                    "date": current.isoformat(),
                    "present": 0,
                    "absent_unjustified": 0,
                    "absent_justified": 0,
                    "total": 0,
                })
            current += timedelta(days=1)

        return result

    def get_group_comparison(
        self,
        date_from: date,
        date_to: date,
    ) -> list[dict]:
        groups = db.session.query(Group).filter(
            Group.deleted_at.is_(None),
        ).order_by(Group.name.asc()).all()
        group_ids = [g.id for g in groups]

        soldier_counts = {
            row[0]: row[1]
            for row in db.session.query(
                Soldier.group_id, func.count(Soldier.id),
            ).filter(
                Soldier.group_id.in_(group_ids),
                Soldier.deleted_at.is_(None),
            ).group_by(Soldier.group_id).all()
        } if group_ids else {}

        stats_rows = db.session.query(
            AttendanceRecord.group_id_snapshot,
            AttendanceRecord.status,
            func.count(AttendanceRecord.id),
        ).filter(
            AttendanceRecord.group_id_snapshot.in_(group_ids),
            AttendanceRecord.attendance_date.between(date_from, date_to),
        ).group_by(
            AttendanceRecord.group_id_snapshot,
            AttendanceRecord.status,
        ).all() if group_ids else []

        stats: dict[uuid.UUID, dict] = {}
        for gid, status, cnt in stats_rows:
            if gid not in stats:
                stats[gid] = {"present": 0, "absent_justified": 0, "absent_unjustified": 0}
            if status in stats[gid]:
                stats[gid][status] += cnt

        result = []
        for group in groups:
            s = stats.get(group.id, {"present": 0, "absent_justified": 0, "absent_unjustified": 0})
            total = s["present"] + s["absent_justified"] + s["absent_unjustified"]
            total_soldiers = soldier_counts.get(group.id, 0)
            present_pct = round(s["present"] / total * 100, 1) if total > 0 else 0.0

            result.append({
                "group_id": str(group.id),
                "group_name": group.name,
                "total_soldiers": total_soldiers,
                "total_recorded": total,
                "present": s["present"],
                "absent_justified": s["absent_justified"],
                "absent_unjustified": s["absent_unjustified"],
                "present_percentage": present_pct,
            })

        return result

    def get_leader_performance(
        self,
        leader_id: uuid.UUID,
        date_from: date,
        date_to: date,
    ) -> dict:
        from app.models.leader import Leader

        leader = db.session.get(Leader, leader_id)
        if not leader or not leader.group_id:
            return {
                "leader_name": "Unknown",
                "group_name": "N/A",
                "total_soldiers": 0,
                "summary": {},
                "daily_breakdown": [],
            }

        summary = self.get_summary(date_from, date_to, leader.group_id)
        breakdown = self.get_daily_breakdown(date_from, date_to, leader.group_id)

        return {
            "leader_name": leader.full_name,
            "group_name": leader.group.name if leader.group else "N/A",
            "total_soldiers": summary["total_soldiers"],
            "summary": summary,
            "daily_breakdown": breakdown,
        }

    def _count_soldiers(self, group_id: uuid.UUID | None = None) -> int:
        q = db.session.query(func.count(Soldier.id)).filter(
            Soldier.deleted_at.is_(None),
        )
        if group_id:
            q = q.filter(Soldier.group_id == group_id)
        return q.scalar() or 0
