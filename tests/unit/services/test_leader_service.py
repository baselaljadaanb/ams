import uuid

import pytest

from app.exceptions.business_exceptions import GroupAlreadyHasLeaderError
from app.exceptions.not_found_exceptions import EntityNotFoundError
from app.exceptions.validation_exceptions import FieldValidationError
from app.services.leader_service import LeaderService


class TestLeaderService:
    def test_create_leader_success(self, db, group):
        service = LeaderService()
        leader = service.create_leader(
            full_name="John Smith",
            pin="1234",
            group_id=group.id,
        )

        assert leader.full_name == "John Smith"
        assert leader.group_id == group.id
        assert leader.is_active is True
        assert leader.id is not None

    def test_create_leader_invalid_name_empty(self, db, group):
        service = LeaderService()
        with pytest.raises(FieldValidationError, match="required"):
            service.create_leader(full_name="", pin="1234", group_id=group.id)

    def test_create_leader_invalid_pin(self, db, group):
        service = LeaderService()
        with pytest.raises(FieldValidationError, match="4 digits"):
            service.create_leader(full_name="John", pin="abc", group_id=group.id)

    def test_create_leader_invalid_pin_short(self, db, group):
        service = LeaderService()
        with pytest.raises(FieldValidationError, match="4 digits"):
            service.create_leader(full_name="John", pin="12", group_id=group.id)

    def test_create_leader_group_already_has_leader(self, db, group):
        service = LeaderService()
        service.create_leader(full_name="John Smith", pin="1234", group_id=group.id)

        with pytest.raises(GroupAlreadyHasLeaderError):
            service.create_leader(full_name="Jane Doe", pin="5678", group_id=group.id)

    def test_get_by_id_success(self, db, group):
        service = LeaderService()
        created = service.create_leader(full_name="John Smith", pin="1234", group_id=group.id)
        fetched = service.get_by_id(created.id)

        assert fetched.id == created.id
        assert fetched.full_name == "John Smith"

    def test_get_by_id_not_found(self, db):
        service = LeaderService()
        with pytest.raises(EntityNotFoundError, match="not found"):
            service.get_by_id(uuid.uuid4())

    def test_list_all(self, db, group):
        service = LeaderService()
        service.create_leader(full_name="Alice", pin="1111", group_id=group.id)

        result = service.list_all()
        assert result["total"] == 1
        assert result["leaders"][0]["full_name"] == "Alice"

    def _make_groups(self, db, count=1):
        from app.models.group import Group
        groups = []
        for i in range(count):
            g = Group(name=f"Test Group {i:03d}")
            db.session.add(g)
            groups.append(g)
        db.session.flush()
        return groups

    def test_list_all_search(self, db, group):
        groups = self._make_groups(db, 2)
        service = LeaderService()
        service.create_leader(full_name="Alice Smith", pin="1111", group_id=groups[0].id)
        service.create_leader(full_name="Bob Jones", pin="2222", group_id=groups[1].id)

        result = service.list_all(search="Alice")
        assert result["total"] == 1
        assert result["leaders"][0]["full_name"] == "Alice Smith"

    def test_list_all_pagination(self, db, group):
        groups = self._make_groups(db, 12)
        service = LeaderService()
        for i in range(12):
            service.create_leader(full_name=f"Leader {i:03d}", pin=f"{i:04d}"[-4:], group_id=groups[i].id)

        page1 = service.list_all(page=1, per_page=5)
        assert len(page1["leaders"]) == 5
        assert page1["pages"] == 3

    def test_list_all_include_inactive(self, db, group):
        service = LeaderService()
        created = service.create_leader(full_name="Alice", pin="1111", group_id=group.id)
        service.deactivate(created.id)

        active_only = service.list_all(include_inactive=False)
        assert active_only["total"] == 0

        with_inactive = service.list_all(include_inactive=True)
        assert with_inactive["total"] == 1

    def test_update_leader_name(self, db, group):
        service = LeaderService()
        created = service.create_leader(full_name="John Smith", pin="1234", group_id=group.id)
        updated = service.update_leader(leader_id=created.id, full_name="John Updated")

        assert updated.full_name == "John Updated"

    def test_update_leader_group(self, db, group):
        from app.models.group import Group
        from app.extensions.database import db as _db
        g2 = Group(name="Another Group")
        _db.session.add(g2)
        _db.session.flush()

        service = LeaderService()
        created = service.create_leader(full_name="John Smith", pin="1234", group_id=group.id)
        updated = service.update_leader(leader_id=created.id, group_id=g2.id)

        assert updated.group_id == g2.id

    def test_update_leader_to_occupied_group_fails(self, db, group):
        from app.models.group import Group
        from app.extensions.database import db as _db
        g2 = Group(name="Another Group")
        _db.session.add(g2)
        _db.session.flush()

        service = LeaderService()
        l1 = service.create_leader(full_name="Leader 1", pin="1111", group_id=group.id)
        service.create_leader(full_name="Leader 2", pin="2222", group_id=g2.id)

        with pytest.raises(GroupAlreadyHasLeaderError):
            service.update_leader(leader_id=l1.id, group_id=g2.id)

    def test_update_leader_not_found(self, db):
        service = LeaderService()
        with pytest.raises(EntityNotFoundError):
            service.update_leader(leader_id=uuid.uuid4(), full_name="Ghost")

    def test_change_pin_success(self, db, group):
        service = LeaderService()
        created = service.create_leader(full_name="John Smith", pin="1234", group_id=group.id)

        result = service.change_pin(leader_id=created.id, new_pin="5678")
        assert result is True

    def test_change_pin_invalid(self, db, group):
        service = LeaderService()
        created = service.create_leader(full_name="John Smith", pin="1234", group_id=group.id)

        with pytest.raises(FieldValidationError):
            service.change_pin(leader_id=created.id, new_pin="abc")

    def test_deactivate_success(self, db, group):
        service = LeaderService()
        created = service.create_leader(full_name="John Smith", pin="1234", group_id=group.id)

        result = service.deactivate(created.id)
        assert result is True

        fetched = service.get_by_id(created.id)
        assert fetched.is_active is False

    def test_deactivate_already_inactive(self, db, group):
        service = LeaderService()
        created = service.create_leader(full_name="John Smith", pin="1234", group_id=group.id)
        service.deactivate(created.id)

        with pytest.raises(FieldValidationError, match="already inactive"):
            service.deactivate(created.id)

    def test_deactivate_not_found(self, db):
        service = LeaderService()
        with pytest.raises(EntityNotFoundError):
            service.deactivate(uuid.uuid4())

    def test_get_by_id_with_group_name(self, db, group):
        service = LeaderService()
        created = service.create_leader(full_name="John Smith", pin="1234", group_id=group.id)
        fetched = service.get_by_id(created.id)

        assert fetched.group.name == "Test Group"
