from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import func

from app.models.leader import Leader
from app.repositories.base_repository import BaseRepository


class LeaderRepository(BaseRepository[Leader]):
    def __init__(self, session):
        super().__init__(session, Leader)

    def get_by_group_id(self, group_id: uuid.UUID) -> Leader | None:
        return self.session.query(Leader).filter(
            Leader.group_id == group_id,
            Leader.is_active.is_(True),
        ).first()

    def list_active(self) -> list[Leader]:
        return self.session.query(Leader).filter(
            Leader.is_active.is_(True),
        ).order_by(Leader.full_name.asc()).all()

    def list_all_with_group(self) -> list[Leader]:
        return self.session.query(Leader).order_by(Leader.full_name.asc()).all()

    def create_leader(
        self,
        full_name: str,
        pin_hash: str,
        pin_hash_lookup: str,
        group_id: uuid.UUID,
    ) -> Leader:
        return self.create(
            full_name=full_name,
            pin_hash=pin_hash,
            pin_hash_lookup=pin_hash_lookup,
            group_id=group_id,
        )

    def update_leader(
        self,
        leader_id: uuid.UUID,
        full_name: str | None = None,
        group_id: uuid.UUID | None = None,
    ) -> Leader | None:
        kwargs = {}
        if full_name is not None:
            kwargs["full_name"] = full_name
        if group_id is not None:
            kwargs["group_id"] = group_id
        if not kwargs:
            return self.get_by_id(leader_id)
        return self.update(leader_id, **kwargs)

    def update_pin(self, leader_id: uuid.UUID, new_pin_hash: str, new_pin_hash_lookup: str | None = None) -> bool:
        values = {
            Leader.pin_hash: new_pin_hash,
            Leader.failed_login_attempts: 0,
            Leader.locked_until: None,
            Leader.updated_at: datetime.now(timezone.utc),
        }
        if new_pin_hash_lookup is not None:
            values[Leader.pin_hash_lookup] = new_pin_hash_lookup
        result = self.session.query(Leader).filter(Leader.id == leader_id).update(values)
        self.session.flush()
        return result > 0

    def deactivate(self, leader_id: uuid.UUID) -> bool:
        result = self.session.query(Leader).filter(Leader.id == leader_id).update({
            Leader.is_active: False,
            Leader.updated_at: datetime.now(timezone.utc),
        })
        self.session.flush()
        return result > 0

    def record_failed_attempt(self, leader_id: uuid.UUID) -> int:
        leader = self.get_by_id(leader_id)
        if leader is None:
            return 0
        new_count = (leader.failed_login_attempts or 0) + 1
        update_values = {Leader.failed_login_attempts: new_count}
        if new_count >= 5:
            from datetime import timedelta
            update_values[Leader.locked_until] = datetime.now(timezone.utc) + timedelta(minutes=15)
        self.session.query(Leader).filter(Leader.id == leader_id).update(update_values)
        self.session.flush()
        return new_count

    def reset_failed_attempts(self, leader_id: uuid.UUID) -> None:
        self.session.query(Leader).filter(Leader.id == leader_id).update({
            Leader.failed_login_attempts: 0,
            Leader.locked_until: None,
        })
        self.session.flush()

    def update_last_login(self, leader_id: uuid.UUID) -> None:
        self.session.query(Leader).filter(Leader.id == leader_id).update({
            Leader.last_login_at: func.now(),
            Leader.failed_login_attempts: 0,
            Leader.locked_until: None,
        })
        self.session.flush()

    def has_attendance_records(self, leader_id: uuid.UUID) -> bool:
        from app.models.attendance_record import AttendanceRecord
        return self.session.query(
            self.session.query(AttendanceRecord).filter(
                AttendanceRecord.recorded_by_leader_id == leader_id,
            ).exists()
        ).scalar()

    def group_has_leader(self, group_id: uuid.UUID) -> bool:
        return self.session.query(
            self.session.query(Leader).filter(
                Leader.group_id == group_id,
                Leader.is_active.is_(True),
            ).exists()
        ).scalar()
