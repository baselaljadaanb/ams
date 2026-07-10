from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from app.exceptions.business_exceptions import (
    AttendanceAlreadyRecordedError,
    PastDateImmutableError,
    FutureDateNotAllowedError,
)
from app.exceptions.not_found_exceptions import EntityNotFoundError
from app.exceptions.validation_exceptions import FieldValidationError
from app.extensions.database import db
from app.repositories.attendance_repository import AttendanceRepository
from app.repositories.group_repository import GroupRepository
from app.repositories.leader_repository import LeaderRepository
from app.repositories.soldier_repository import SoldierRepository
from app.utils.constants import AttendanceStatus


class AttendanceService:
    def __init__(self):
        self._attendance_repo = AttendanceRepository(db.session)
        self._soldier_repo = SoldierRepository(db.session)
        self._group_repo = GroupRepository(db.session)
        self._leader_repo = LeaderRepository(db.session)

    def get_by_id(self, record_id: uuid.UUID) -> dict:
        record = self._attendance_repo.get_by_id(record_id)
        if not record:
            raise EntityNotFoundError("AttendanceRecord", str(record_id))
        return self._record_to_dict(record)

    def list_by_group(self, group_id: uuid.UUID, attendance_date: date | None = None) -> list[dict]:
        target_date = attendance_date or date.today()
        records = self._attendance_repo.list_by_group_and_date(group_id, target_date)
        return [self._record_to_dict(r) for r in records]

    def record_attendance(
        self,
        soldier_id: uuid.UUID,
        status: str,
        date_recorded: date,
        recorded_by: uuid.UUID,
        recorded_by_role: str,
        justification: str | None = None,
    ) -> dict:
        today = date.today()
        if date_recorded > today:
            raise FutureDateNotAllowedError()
        if date_recorded < today:
            raise PastDateImmutableError()

        soldier = self._soldier_repo.get_by_id(soldier_id)
        if not soldier:
            raise EntityNotFoundError("Soldier", str(soldier_id))

        resolved_leader_id = recorded_by
        if recorded_by_role == "leader":
            leader_raw = str(recorded_by)
            if leader_raw.startswith("leader_"):
                leader_raw = leader_raw[len("leader_"):]
            try:
                resolved_leader_id = uuid.UUID(leader_raw)
            except (ValueError, AttributeError):
                resolved_leader_id = recorded_by
            leader = self._leader_repo.get_by_id(resolved_leader_id)
            if not leader:
                raise EntityNotFoundError("Leader", str(recorded_by))

        group = self._group_repo.get_by_id(soldier.group_id)
        group_name = group.name if group else "Unknown"

        record = self._attendance_repo.upsert(
            soldier_id=soldier_id,
            attendance_date=date_recorded,
            status=status,
            group_id_snapshot=soldier.group_id,
            group_name_snapshot=group_name,
            recorded_by_leader_id=resolved_leader_id if recorded_by_role == "leader" else None,
            justification_reason=justification,
        )
        return self._record_to_dict(record)

    def record_bulk_attendance(
        self,
        records: list[dict],
        date_recorded: date,
        recorded_by: uuid.UUID,
        recorded_by_role: str,
    ) -> list[dict]:
        results = []
        today = date.today()
        if date_recorded != today:
            raise ValueError("Bulk attendance can only be recorded for today.")

        for entry in records:
            result = self.record_attendance(
                soldier_id=entry["soldier_id"],
                status=entry["status"],
                date_recorded=date_recorded,
                recorded_by=recorded_by,
                recorded_by_role=recorded_by_role,
                justification=entry.get("justification"),
            )
            results.append(result)
        return results

    def update_attendance(
        self,
        record_id: uuid.UUID,
        status: str,
        justification: str | None = None,
    ) -> dict:
        today = date.today()
        record = self._attendance_repo.get_by_id(record_id)
        if not record:
            raise EntityNotFoundError("AttendanceRecord", str(record_id))
        if record.attendance_date < today:
            raise PastDateImmutableError()

        record.status = status
        record.justification_reason = justification
        record.updated_at = datetime.now(timezone.utc)
        db.session.flush()
        return self._record_to_dict(record)

    def get_history(
        self,
        date_from: date | None = None,
        date_to: date | None = None,
        group_id: uuid.UUID | None = None,
        soldier_id: uuid.UUID | None = None,
        status_filter: str | None = None,
        page: int = 1,
        per_page: int = 25,
        sort_by: str = "attendance_date",
        sort_order: str = "desc",
    ) -> dict:
        offset = (page - 1) * per_page
        items, total = self._attendance_repo.list_history(
            date_from=date_from,
            date_to=date_to,
            group_id=group_id,
            soldier_id=soldier_id,
            status_filter=status_filter,
            sort_by=sort_by,
            sort_order=sort_order,
            offset=offset,
            limit=per_page,
        )
        return {
            "records": [self._record_to_dict(r) for r in items],
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": (total + per_page - 1) // per_page if total > 0 else 0,
        }

    def get_daily_summary(self, attendance_date: date | None = None) -> dict:
        target_date = attendance_date or date.today()
        summary = self._attendance_repo.get_daily_summary(target_date)
        total = sum(summary.values())
        summary["total"] = total
        return summary

    def get_group_summary(
        self,
        group_id: uuid.UUID,
        date_from: date,
        date_to: date,
    ) -> list[dict]:
        return self._attendance_repo.get_group_summary(group_id, date_from, date_to)

    def get_statistics(
        self,
        date_from: date,
        date_to: date,
        group_id: uuid.UUID | None = None,
    ) -> dict:
        return self._attendance_repo.get_statistics(date_from, date_to, group_id)

    def list_group_soldiers_with_status(
        self,
        group_id: uuid.UUID,
        attendance_date: date | None = None,
    ) -> list[dict]:
        target_date = attendance_date or date.today()
        soldiers = self._soldier_repo.list_by_group(group_id)
        records = self._attendance_repo.list_by_group_and_date(group_id, target_date)
        record_map = {r.soldier_id: r for r in records}

        result = []
        for s in soldiers:
            record = record_map.get(s.id)
            result.append({
                "soldier_id": s.id,
                "soldier_name": s.full_name,
                "military_number": s.military_number,
                "battalion": s.battalion,
                "company": s.company,
                "status": record.status if record else None,
                "justification": record.justification_reason if record else None,
                "record_id": record.id if record else None,
            })
        return result

    @staticmethod
    def _record_to_dict(record) -> dict:
        return {
            "id": record.id,
            "soldier_id": record.soldier_id,
            "soldier_name": record.soldier.full_name if record.soldier else None,
            "military_number": record.soldier.military_number if record.soldier else None,
            "attendance_date": record.attendance_date.isoformat() if record.attendance_date else None,
            "status": record.status,
            "justification_reason": record.justification_reason,
            "group_id_snapshot": record.group_id_snapshot,
            "group_name_snapshot": record.group_name_snapshot,
            "recorded_by_leader_id": record.recorded_by_leader_id,
            "recorded_by": record.recorded_by_leader.full_name if record.recorded_by_leader else None,
            "created_at": record.created_at.isoformat() if record.created_at else None,
            "updated_at": record.updated_at.isoformat() if record.updated_at else None,
        }
