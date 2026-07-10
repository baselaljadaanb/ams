from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import func

from app.models.group import Group
from app.repositories.base_repository import BaseRepository


class GroupRepository(BaseRepository[Group]):
    def __init__(self, session):
        super().__init__(session, Group)

    def get_by_name(self, name: str) -> Group | None:
        return self.session.query(Group).filter(
            Group.name == name,
            Group.deleted_at.is_(None),
        ).first()

    def list_active(self) -> list[Group]:
        return self.session.query(Group).filter(
            Group.deleted_at.is_(None),
        ).order_by(Group.name.asc()).all()

    def list_available_for_leader(self) -> list[Group]:
        from app.models.leader import Leader
        return self.session.query(Group).outerjoin(
            Leader, Leader.group_id == Group.id,
        ).filter(
            Group.deleted_at.is_(None),
            Leader.id.is_(None),
        ).order_by(Group.name.asc()).all()

    def create_group(self, name: str, description: str | None = None) -> Group:
        return self.create(name=name, description=description)

    def update_group(self, group_id: uuid.UUID, name: str, description: str | None = None) -> Group | None:
        return self.update(group_id, name=name, description=description)

    def soft_delete(self, group_id: uuid.UUID) -> bool:
        group = self.session.get(Group, group_id)
        if group is None or group.deleted_at is not None:
            return False
        group.deleted_at = datetime.now(timezone.utc)
        self.session.flush()
        return True

    def soldier_count(self, group_id: uuid.UUID) -> int:
        from app.models.soldier import Soldier
        return self.session.query(func.count(Soldier.id)).filter(
            Soldier.group_id == group_id,
            Soldier.deleted_at.is_(None),
        ).scalar() or 0

    def leader_count(self, group_id: uuid.UUID) -> int:
        from app.models.leader import Leader
        return self.session.query(func.count(Leader.id)).filter(
            Leader.group_id == group_id,
            Leader.is_active.is_(True),
        ).scalar() or 0

    def name_exists(self, name: str, exclude_id: uuid.UUID | None = None) -> bool:
        query = self.session.query(Group).filter(
            Group.name == name,
            Group.deleted_at.is_(None),
        )
        if exclude_id:
            query = query.filter(Group.id != exclude_id)
        return query.first() is not None
