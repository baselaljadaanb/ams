from __future__ import annotations

import uuid
from typing import Any

from flask import current_app

from sqlalchemy import func

from app.exceptions.business_exceptions import GroupNotEmptyError
from app.exceptions.not_found_exceptions import EntityNotFoundError
from app.exceptions.validation_exceptions import FieldValidationError
from app.extensions.database import db
from app.models.group import Group
from app.models.leader import Leader
from app.models.soldier import Soldier
from app.repositories.group_repository import GroupRepository
from app.validators.group_validators import validate_group_name


class GroupService:
    def __init__(self) -> None:
        self.repo = GroupRepository(db.session)

    def get_by_id(self, group_id: uuid.UUID) -> Any:
        group = self.repo.get_by_id(group_id)
        if not group or group.deleted_at is not None:
            raise EntityNotFoundError("Group", str(group_id))
        return group

    def get_by_name(self, name: str) -> Any | None:
        return self.repo.get_by_name(name)

    def list_all(
        self,
        search: str | None = None,
        sort_by: str = "name",
        sort_order: str = "asc",
        page: int = 1,
        per_page: int = 10,
    ) -> dict[str, Any]:
        query = db.session.query(self.repo.model_class).filter(
            self.repo.model_class.deleted_at.is_(None),
        )

        if search:
            query = query.filter(
                self.repo.model_class.name.ilike(f"%{search}%"),
            )

        total = query.count()

        allowed_sort = {"name", "created_at", "updated_at"}
        if sort_by in allowed_sort:
            sort_col = getattr(self.repo.model_class, sort_by)
            query = query.order_by(
                sort_col.desc() if sort_order == "desc" else sort_col.asc(),
            )
        else:
            query = query.order_by(self.repo.model_class.name.asc())

        offset = (page - 1) * per_page
        groups = query.offset(offset).limit(per_page).all()

        group_ids = [g.id for g in groups]

        soldier_counts = {
            row[0]: row[1]
            for row in db.session.query(
                Soldier.group_id,
                func.count(Soldier.id),
            ).filter(
                Soldier.group_id.in_(group_ids),
                Soldier.deleted_at.is_(None),
            ).group_by(Soldier.group_id).all()
        } if group_ids else {}

        leader_counts = {
            row[0]: row[1]
            for row in db.session.query(
                Leader.group_id,
                func.count(Leader.id),
            ).filter(
                Leader.group_id.in_(group_ids),
                Leader.is_active.is_(True),
            ).group_by(Leader.group_id).all()
        } if group_ids else {}

        group_data = []
        for g in groups:
            group_data.append({
                "id": g.id,
                "name": g.name,
                "description": g.description,
                "soldiers_count": soldier_counts.get(g.id, 0),
                "leaders_count": leader_counts.get(g.id, 0),
                "created_at": g.created_at,
                "updated_at": g.updated_at,
            })

        return {
            "groups": group_data,
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": (total + per_page - 1) // per_page if total > 0 else 1,
        }

    def create_group(
        self,
        name: str,
        description: str | None = None,
    ) -> Any:
        name = validate_group_name(name)

        if self.repo.name_exists(name):
            raise FieldValidationError("name", "A group with this name already exists.")

        if description:
            description = description.strip()
            if len(description) > 500:
                raise FieldValidationError(
                    "description",
                    "Description must not exceed 500 characters.",
                )

        group = self.repo.create_group(name=name, description=description or None)
        db.session.flush()

        current_app.logger.info("Group created: %s (id=%s)", group.name, group.id)
        return group

    def update_group(
        self,
        group_id: uuid.UUID,
        name: str,
        description: str | None = None,
    ) -> Any:
        group = self.get_by_id(group_id)

        name = validate_group_name(name)

        if self.repo.name_exists(name, exclude_id=group_id):
            raise FieldValidationError("name", "A group with this name already exists.")

        if description:
            description = description.strip()
            if len(description) > 500:
                raise FieldValidationError(
                    "description",
                    "Description must not exceed 500 characters.",
                )

        updated = self.repo.update_group(
            group_id=group_id,
            name=name,
            description=description or None,
        )
        db.session.flush()

        current_app.logger.info("Group updated: %s (id=%s)", name, group_id)
        return updated

    def delete_group(self, group_id: uuid.UUID) -> bool:
        group = self.get_by_id(group_id)

        soldier_count = self.repo.soldier_count(group_id)
        if soldier_count > 0:
            raise GroupNotEmptyError(group.name, soldier_count)

        result = self.repo.soft_delete(group_id)
        db.session.flush()

        if result:
            current_app.logger.info("Group soft-deleted: %s (id=%s)", group.name, group_id)
        return result

    def list_all_basic(self) -> list[dict]:
        rows = db.session.query(Group).filter(
            Group.deleted_at.is_(None),
        ).order_by(Group.name.asc()).all()
        return [{"id": g.id, "name": g.name, "description": g.description} for g in rows]

    def list_available_for_leader(self) -> list[Any]:
        return self.repo.list_available_for_leader()

    def name_exists(self, name: str, exclude_id: uuid.UUID | None = None) -> bool:
        return self.repo.name_exists(name, exclude_id=exclude_id)
