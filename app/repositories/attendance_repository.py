from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import func

from app.models.attendance_record import AttendanceRecord
from app.models.soldier import Soldier
from app.repositories.base_repository import BaseRepository


class AttendanceRepository(BaseRepository[AttendanceRecord]):
    def __init__(self, session):
        super().__init__(session, AttendanceRecord)

    def find_existing(self, soldier_id: uuid.UUID, attendance_date: date) -> AttendanceRecord | None:
        return self.session.query(AttendanceRecord).filter(
            AttendanceRecord.soldier_id == soldier_id,
            AttendanceRecord.attendance_date == attendance_date,
        ).first()

    def upsert(
        self,
        soldier_id: uuid.UUID,
        attendance_date: date,
        status: str,
        group_id_snapshot: uuid.UUID,
        group_name_snapshot: str,
        recorded_by_leader_id: uuid.UUID | None,
        justification_reason: str | None = None,
    ) -> AttendanceRecord:
        existing = self.find_existing(soldier_id, attendance_date)
        if existing:
            existing.status = status
            existing.justification_reason = justification_reason
            existing.group_id_snapshot = group_id_snapshot
            existing.group_name_snapshot = group_name_snapshot
            existing.recorded_by_leader_id = recorded_by_leader_id
            existing.updated_at = datetime.now(timezone.utc)
            self.session.flush()
            return existing

        record = AttendanceRecord(
            soldier_id=soldier_id,
            attendance_date=attendance_date,
            status=status,
            justification_reason=justification_reason,
            group_id_snapshot=group_id_snapshot,
            group_name_snapshot=group_name_snapshot,
            recorded_by_leader_id=recorded_by_leader_id,
        )
        self.session.add(record)
        self.session.flush()
        return record

    def list_by_group_and_date(
        self,
        group_id: uuid.UUID,
        attendance_date: date,
    ) -> list[AttendanceRecord]:
        return self.session.query(AttendanceRecord).join(
            Soldier, Soldier.id == AttendanceRecord.soldier_id,
        ).filter(
            Soldier.group_id == group_id,
            Soldier.deleted_at.is_(None),
            AttendanceRecord.attendance_date == attendance_date,
        ).all()

    def list_by_date(self, attendance_date: date) -> list[AttendanceRecord]:
        return self.session.query(AttendanceRecord).filter(
            AttendanceRecord.attendance_date == attendance_date,
        ).all()

    def list_history(
        self,
        date_from: date | None = None,
        date_to: date | None = None,
        group_id: uuid.UUID | None = None,
        soldier_id: uuid.UUID | None = None,
        status_filter: str | None = None,
        sort_by: str = "attendance_date",
        sort_order: str = "desc",
        offset: int = 0,
        limit: int = 25,
    ) -> tuple[list[AttendanceRecord], int]:
        q = self.session.query(AttendanceRecord)

        if date_from:
            q = q.filter(AttendanceRecord.attendance_date >= date_from)
        if date_to:
            q = q.filter(AttendanceRecord.attendance_date <= date_to)
        if group_id:
            q = q.filter(AttendanceRecord.group_id_snapshot == group_id)
        if soldier_id:
            q = q.filter(AttendanceRecord.soldier_id == soldier_id)
        if status_filter:
            q = q.filter(AttendanceRecord.status == status_filter)

        total = q.count()

        sort_map = {
            "attendance_date": AttendanceRecord.attendance_date,
            "status": AttendanceRecord.status,
            "created_at": AttendanceRecord.created_at,
        }
        sort_col = sort_map.get(sort_by, AttendanceRecord.attendance_date)
        q = q.order_by(sort_col.desc() if sort_order == "desc" else sort_col.asc())

        items = q.offset(offset).limit(limit).all()
        return items, total

    def get_daily_summary(self, attendance_date: date) -> dict:
        rows = self.session.query(
            AttendanceRecord.status,
            func.count(AttendanceRecord.id),
        ).filter(
            AttendanceRecord.attendance_date == attendance_date,
        ).group_by(AttendanceRecord.status).all()

        summary = {"present": 0, "absent_unjustified": 0, "absent_justified": 0}
        for status, count in rows:
            if status in summary:
                summary[status] = count
        return summary

    def get_group_summary(
        self,
        group_id: uuid.UUID,
        date_from: date,
        date_to: date,
    ) -> list[dict]:
        rows = self.session.query(
            AttendanceRecord.attendance_date,
            AttendanceRecord.status,
            func.count(AttendanceRecord.id),
        ).filter(
            AttendanceRecord.group_id_snapshot == group_id,
            AttendanceRecord.attendance_date.between(date_from, date_to),
        ).group_by(
            AttendanceRecord.attendance_date,
            AttendanceRecord.status,
        ).order_by(AttendanceRecord.attendance_date.asc()).all()

        result = []
        current_date = None
        entry = None
        for row_date, status, count in rows:
            if row_date != current_date:
                if entry:
                    result.append(entry)
                current_date = row_date
                entry = {
                    "date": row_date.isoformat(),
                    "present": 0,
                    "absent_unjustified": 0,
                    "absent_justified": 0,
                    "total": 0,
                }
            if entry and status in entry:
                entry[status] = count
                entry["total"] += count
        if entry:
            result.append(entry)
        return result

    def count_recorded_today(self, group_id: uuid.UUID, attendance_date: date) -> int:
        return self.session.query(func.count(AttendanceRecord.id)).join(
            Soldier, Soldier.id == AttendanceRecord.soldier_id,
        ).filter(
            Soldier.group_id == group_id,
            Soldier.deleted_at.is_(None),
            AttendanceRecord.attendance_date == attendance_date,
        ).scalar() or 0

    def get_statistics(
        self,
        date_from: date,
        date_to: date,
        group_id: uuid.UUID | None = None,
    ) -> dict:
        q = self.session.query(
            AttendanceRecord.status,
            func.count(AttendanceRecord.id),
        ).filter(
            AttendanceRecord.attendance_date.between(date_from, date_to),
        )
        if group_id:
            q = q.filter(AttendanceRecord.group_id_snapshot == group_id)
        rows = q.group_by(AttendanceRecord.status).all()

        total = sum(count for _, count in rows)
        stats = {"present": 0, "absent_unjustified": 0, "absent_justified": 0, "total": total}
        for status, count in rows:
            if status in stats:
                stats[status] = count
        if total > 0:
            stats["present_percentage"] = round(stats["present"] / total * 100, 2)
            stats["absent_unjustified_percentage"] = round(stats["absent_unjustified"] / total * 100, 2)
            stats["absent_justified_percentage"] = round(stats["absent_justified"] / total * 100, 2)
        else:
            stats["present_percentage"] = 0.0
            stats["absent_unjustified_percentage"] = 0.0
            stats["absent_justified_percentage"] = 0.0
        return stats
