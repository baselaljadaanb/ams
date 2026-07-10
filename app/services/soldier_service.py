from __future__ import annotations

import uuid
from typing import Any

from flask import current_app

from sqlalchemy import func

from app.exceptions.business_exceptions import DuplicateMilitaryNumberError
from app.exceptions.not_found_exceptions import EntityNotFoundError
from app.exceptions.validation_exceptions import FieldValidationError
from app.extensions.database import db
from app.models.attendance_record import AttendanceRecord
from app.repositories.soldier_repository import SoldierRepository
from app.utils.constants import AttendanceStatus
from app.validators.soldier_validators import validate_military_number, validate_soldier_name


class SoldierService:
    def __init__(self) -> None:
        self.repo = SoldierRepository(db.session)

    def get_by_id(self, soldier_id: uuid.UUID) -> Any:
        soldier = self.repo.get_by_id(soldier_id)
        if soldier is None or soldier.deleted_at is not None:
            raise EntityNotFoundError("Soldier", str(soldier_id))
        return soldier

    def list_all(
        self,
        search: str | None = None,
        group_id: uuid.UUID | None = None,
        company: str | None = None,
        battalion: str | None = None,
        sort_by: str = "full_name",
        sort_order: str = "asc",
        page: int = 1,
        per_page: int = 25,
    ) -> dict[str, Any]:
        offset = (page - 1) * per_page
        items, total = self.repo.search(
            query_str=search,
            group_id=group_id,
            company=company,
            battalion=battalion,
            sort_by=sort_by,
            sort_order=sort_order,
            offset=offset,
            limit=per_page,
        )

        soldier_data = []
        for s in items:
            soldier_data.append({
                "id": s.id,
                "military_number": s.military_number,
                "full_name": s.full_name,
                "battalion": s.battalion,
                "company": s.company,
                "group_id": s.group_id,
                "group_name": s.group.name if s.group else None,
                "created_at": s.created_at,
            })

        return {
            "soldiers": soldier_data,
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": (total + per_page - 1) // per_page if total > 0 else 1,
        }

    def list_by_group(
        self,
        group_id: uuid.UUID,
        search: str | None = None,
        sort_by: str = "full_name",
        sort_order: str = "asc",
    ) -> list[dict[str, Any]]:
        items, _ = self.repo.search(
            query_str=search,
            group_id=group_id,
            sort_by=sort_by,
            sort_order=sort_order,
            limit=1000,
        )
        return [{
            "id": s.id,
            "military_number": s.military_number,
            "full_name": s.full_name,
            "battalion": s.battalion,
            "company": s.company,
        } for s in items]

    def create_soldier(
        self,
        military_number: str,
        full_name: str,
        battalion: str,
        company: str,
        group_id: uuid.UUID,
    ) -> Any:
        military_number = validate_military_number(military_number)
        full_name = validate_soldier_name(full_name)

        if not battalion or not battalion.strip():
            raise FieldValidationError("battalion", "Battalion is required.")
        if not company or not company.strip():
            raise FieldValidationError("company", "Company is required.")

        if self.repo.military_number_exists(military_number):
            raise DuplicateMilitaryNumberError(military_number)

        soldier = self.repo.create_soldier(
            military_number=military_number,
            full_name=full_name,
            battalion=battalion.strip(),
            company=company.strip(),
            group_id=group_id,
        )
        db.session.flush()

        current_app.logger.info(
            "Soldier created: %s (%s) in group %s",
            soldier.full_name, soldier.military_number, group_id,
        )
        return soldier

    def update_soldier(
        self,
        soldier_id: uuid.UUID,
        military_number: str | None = None,
        full_name: str | None = None,
        battalion: str | None = None,
        company: str | None = None,
        group_id: uuid.UUID | None = None,
    ) -> Any:
        soldier = self.get_by_id(soldier_id)

        if military_number is not None:
            military_number = validate_military_number(military_number)
            if self.repo.military_number_exists(military_number, exclude_id=soldier_id):
                raise DuplicateMilitaryNumberError(military_number)

        if full_name is not None:
            full_name = validate_soldier_name(full_name)

        if battalion is not None and not battalion.strip():
            raise FieldValidationError("battalion", "Battalion is required.")
        if company is not None and not company.strip():
            raise FieldValidationError("company", "Company is required.")

        updated = self.repo.update_soldier(
            soldier_id=soldier_id,
            military_number=military_number,
            full_name=full_name,
            battalion=battalion.strip() if battalion else None,
            company=company.strip() if company else None,
            group_id=group_id,
        )
        db.session.flush()

        current_app.logger.info("Soldier updated: %s (id=%s)", soldier.full_name, soldier_id)
        return updated

    def transfer_soldier(self, soldier_id: uuid.UUID, new_group_id: uuid.UUID) -> Any:
        soldier = self.get_by_id(soldier_id)
        updated = self.repo.transfer(soldier_id, new_group_id)
        db.session.flush()

        current_app.logger.info(
            "Soldier transferred: %s from group %s to group %s",
            soldier.full_name, soldier.group_id, new_group_id,
        )
        return updated

    def get_attendance_statistics(self, soldier_ids: list[uuid.UUID]) -> dict[uuid.UUID, dict[str, int]]:
        if not soldier_ids:
            return {}
        rows = db.session.query(
            AttendanceRecord.soldier_id,
            AttendanceRecord.status,
            func.count(AttendanceRecord.id),
        ).filter(
            AttendanceRecord.soldier_id.in_(soldier_ids),
        ).group_by(
            AttendanceRecord.soldier_id,
            AttendanceRecord.status,
        ).all()
        result: dict[uuid.UUID, dict[str, int]] = {}
        for sid, status, cnt in rows:
            if sid not in result:
                result[sid] = {"present": 0, "absent": 0}
            if status == AttendanceStatus.PRESENT.value:
                result[sid]["present"] += cnt
            elif status in (AttendanceStatus.ABSENT_UNJUSTIFIED.value, AttendanceStatus.ABSENT_JUSTIFIED.value):
                result[sid]["absent"] += cnt
        return result

    def deactivate_soldier(self, soldier_id: uuid.UUID) -> bool:
        soldier = self.get_by_id(soldier_id)

        if soldier.deleted_at is not None:
            raise FieldValidationError("is_active", "Soldier is already inactive.")

        result = self.repo.soft_delete(soldier_id)
        db.session.flush()

        if result:
            current_app.logger.info("Soldier deactivated: %s (id=%s)", soldier.full_name, soldier_id)
        return result
