from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import func, or_

from app.models.soldier import Soldier
from app.repositories.base_repository import BaseRepository


class SoldierRepository(BaseRepository[Soldier]):
    def __init__(self, session):
        super().__init__(session, Soldier)

    def get_by_military_number(self, military_number: str) -> Soldier | None:
        return self.session.query(Soldier).filter(
            Soldier.military_number == military_number,
            Soldier.deleted_at.is_(None),
        ).first()

    def list_active(self) -> list[Soldier]:
        return self.session.query(Soldier).filter(
            Soldier.deleted_at.is_(None),
        ).order_by(Soldier.full_name.asc()).all()

    def list_by_group(self, group_id: uuid.UUID) -> list[Soldier]:
        return self.session.query(Soldier).filter(
            Soldier.group_id == group_id,
            Soldier.deleted_at.is_(None),
        ).order_by(Soldier.full_name.asc()).all()

    def create_soldier(
        self,
        military_number: str,
        full_name: str,
        battalion: str,
        company: str,
        group_id: uuid.UUID,
    ) -> Soldier:
        return self.create(
            military_number=military_number,
            full_name=full_name,
            battalion=battalion,
            company=company,
            group_id=group_id,
        )

    def update_soldier(
        self,
        soldier_id: uuid.UUID,
        military_number: str | None = None,
        full_name: str | None = None,
        battalion: str | None = None,
        company: str | None = None,
        group_id: uuid.UUID | None = None,
    ) -> Soldier | None:
        kwargs = {}
        if military_number is not None:
            kwargs["military_number"] = military_number
        if full_name is not None:
            kwargs["full_name"] = full_name
        if battalion is not None:
            kwargs["battalion"] = battalion
        if company is not None:
            kwargs["company"] = company
        if group_id is not None:
            kwargs["group_id"] = group_id
        if not kwargs:
            return self.get_by_id(soldier_id)
        return self.update(soldier_id, **kwargs)

    def transfer(self, soldier_id: uuid.UUID, new_group_id: uuid.UUID) -> Soldier | None:
        return self.update(soldier_id, group_id=new_group_id)

    def soft_delete(self, soldier_id: uuid.UUID) -> bool:
        soldier = self.session.get(Soldier, soldier_id)
        if soldier is None or soldier.deleted_at is not None:
            return False
        soldier.deleted_at = datetime.now(timezone.utc)
        self.session.flush()
        return True

    def count_by_group(self, group_id: uuid.UUID) -> int:
        return self.session.query(func.count(Soldier.id)).filter(
            Soldier.group_id == group_id,
            Soldier.deleted_at.is_(None),
        ).scalar() or 0

    def military_number_exists(self, military_number: str, exclude_id: uuid.UUID | None = None) -> bool:
        query = self.session.query(Soldier).filter(
            Soldier.military_number == military_number,
            Soldier.deleted_at.is_(None),
        )
        if exclude_id:
            query = query.filter(Soldier.id != exclude_id)
        return query.first() is not None

    def search(
        self,
        query_str: str | None = None,
        group_id: uuid.UUID | None = None,
        company: str | None = None,
        battalion: str | None = None,
        include_deleted: bool = False,
        sort_by: str = "full_name",
        sort_order: str = "asc",
        offset: int = 0,
        limit: int = 25,
    ) -> tuple[list[Soldier], int]:
        q = self.session.query(Soldier)

        if not include_deleted:
            q = q.filter(Soldier.deleted_at.is_(None))

        if query_str:
            pattern = f"%{query_str}%"
            q = q.filter(
                or_(
                    Soldier.military_number.ilike(pattern),
                    Soldier.full_name.ilike(pattern),
                )
            )

        if group_id:
            q = q.filter(Soldier.group_id == group_id)
        if company:
            q = q.filter(Soldier.company == company)
        if battalion:
            q = q.filter(Soldier.battalion == battalion)

        total = q.count()

        if hasattr(Soldier, sort_by):
            sort_col = getattr(Soldier, sort_by)
            q = q.order_by(sort_col.desc() if sort_order == "desc" else sort_col.asc())
        else:
            q = q.order_by(Soldier.full_name.asc())

        items = q.offset(offset).limit(limit).all()
        return items, total
