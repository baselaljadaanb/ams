from __future__ import annotations

import hashlib
import uuid
from typing import Any

from flask import current_app

from app.exceptions.business_exceptions import GroupAlreadyHasLeaderError
from app.exceptions.not_found_exceptions import EntityNotFoundError
from app.exceptions.validation_exceptions import FieldValidationError
from app.extensions.bcrypt import bcrypt
from app.extensions.database import db
from app.repositories.leader_repository import LeaderRepository
from app.validators.leader_validators import validate_leader_name, validate_pin


class LeaderService:
    def __init__(self) -> None:
        self.repo = LeaderRepository(db.session)

    def get_by_id(self, leader_id: uuid.UUID) -> Any:
        leader = self.repo.get_by_id(leader_id)
        if leader is None:
            raise EntityNotFoundError("Leader", str(leader_id))
        return leader

    def list_all(
        self,
        search: str | None = None,
        sort_by: str = "full_name",
        sort_order: str = "asc",
        page: int = 1,
        per_page: int = 10,
        include_inactive: bool = False,
    ) -> dict[str, Any]:
        query = db.session.query(self.repo.model_class)

        if not include_inactive:
            query = query.filter(self.repo.model_class.is_active.is_(True))

        if search:
            query = query.filter(
                self.repo.model_class.full_name.ilike(f"%{search}%"),
            )

        total = query.count()

        allowed_sort = {"full_name", "created_at", "updated_at", "is_active"}
        if sort_by in allowed_sort:
            sort_col = getattr(self.repo.model_class, sort_by)
            query = query.order_by(
                sort_col.desc() if sort_order == "desc" else sort_col.asc(),
            )
        else:
            query = query.order_by(self.repo.model_class.full_name.asc())

        offset = (page - 1) * per_page
        leaders = query.offset(offset).limit(per_page).all()

        leader_data = []
        for ldr in leaders:
            leader_data.append({
                "id": ldr.id,
                "full_name": ldr.full_name,
                "group_id": ldr.group_id,
                "group_name": ldr.group.name if ldr.group else None,
                "is_active": ldr.is_active,
                "last_login_at": ldr.last_login_at,
                "failed_login_attempts": ldr.failed_login_attempts,
                "created_at": ldr.created_at,
                "updated_at": ldr.updated_at,
            })

        return {
            "leaders": leader_data,
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": (total + per_page - 1) // per_page if total > 0 else 1,
        }

    def create_leader(
        self,
        full_name: str,
        pin: str,
        group_id: uuid.UUID,
    ) -> Any:
        full_name = validate_leader_name(full_name)
        validate_pin(pin)

        if self.repo.group_has_leader(group_id):
            from app.models.group import Group as GroupModel
            group = db.session.query(GroupModel).filter(GroupModel.id == group_id).first()
            group_name = group.name if group else "Unknown"
            raise GroupAlreadyHasLeaderError(group_name)

        pin_hash = bcrypt.generate_password_hash(pin).decode("utf-8")
        pin_hash_lookup = hashlib.sha256(pin.encode()).hexdigest()
        leader = self.repo.create_leader(
            full_name=full_name,
            pin_hash=pin_hash,
            pin_hash_lookup=pin_hash_lookup,
            group_id=group_id,
        )
        db.session.flush()

        current_app.logger.info("Leader created: %s (id=%s)", leader.full_name, leader.id)
        return leader

    def update_leader(
        self,
        leader_id: uuid.UUID,
        full_name: str | None = None,
        group_id: uuid.UUID | None = None,
    ) -> Any:
        leader = self.get_by_id(leader_id)

        if full_name is not None:
            full_name = validate_leader_name(full_name)

        if group_id is not None and group_id != leader.group_id:
            if self.repo.group_has_leader(group_id):
                from app.models.group import Group as GroupModel
                group = db.session.query(GroupModel).filter(GroupModel.id == group_id).first()
                group_name = group.name if group else "Unknown"
                raise GroupAlreadyHasLeaderError(group_name)

        updated = self.repo.update_leader(
            leader_id=leader_id,
            full_name=full_name,
            group_id=group_id,
        )
        db.session.flush()

        current_app.logger.info("Leader updated: %s (id=%s)", full_name or leader.full_name, leader_id)
        return updated

    def update_profile(self, leader_id: uuid.UUID, full_name: str) -> Any:
        validate_leader_name(full_name)
        return self.repo.update_leader(leader_id, full_name=full_name)

    def change_pin(self, leader_id: uuid.UUID, new_pin: str) -> bool:
        leader = self.get_by_id(leader_id)
        validate_pin(new_pin)

        new_pin_hash = bcrypt.generate_password_hash(new_pin).decode("utf-8")
        new_pin_hash_lookup = hashlib.sha256(new_pin.encode()).hexdigest()
        result = self.repo.update_pin(leader_id, new_pin_hash, new_pin_hash_lookup)
        db.session.flush()

        if result:
            current_app.logger.info("PIN changed for leader: %s (id=%s)", leader.full_name, leader_id)
        return result

    def deactivate(self, leader_id: uuid.UUID) -> bool:
        leader = self.get_by_id(leader_id)

        if not leader.is_active:
            raise FieldValidationError("is_active", "Leader is already inactive.")

        result = self.repo.deactivate(leader_id)
        db.session.flush()

        if result:
            current_app.logger.info("Leader deactivated: %s (id=%s)", leader.full_name, leader_id)
        return result

    def has_attendance_records(self, leader_id: uuid.UUID) -> bool:
        return self.repo.has_attendance_records(leader_id)
