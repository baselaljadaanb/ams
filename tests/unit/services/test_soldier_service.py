import uuid

import pytest

from app.exceptions.business_exceptions import DuplicateMilitaryNumberError
from app.exceptions.not_found_exceptions import EntityNotFoundError
from app.exceptions.validation_exceptions import FieldValidationError
from app.services.soldier_service import SoldierService


class TestSoldierService:
    def test_create_soldier_success(self, db, group):
        service = SoldierService()
        s = service.create_soldier(
            military_number="12345",
            full_name="John Smith",
            battalion="1st BN",
            company="A Co",
            group_id=group.id,
        )
        assert s.military_number == "12345"
        assert s.full_name == "John Smith"
        assert s.battalion == "1st BN"
        assert s.company == "A Co"
        assert s.group_id == group.id

    def test_create_soldier_duplicate_number(self, db, group):
        service = SoldierService()
        service.create_soldier(
            military_number="12345", full_name="John Smith",
            battalion="1st BN", company="A Co", group_id=group.id,
        )
        with pytest.raises(DuplicateMilitaryNumberError):
            service.create_soldier(
                military_number="12345", full_name="Jane Doe",
                battalion="2nd BN", company="B Co", group_id=group.id,
            )

    def test_create_soldier_invalid_name(self, db, group):
        service = SoldierService()
        with pytest.raises(FieldValidationError):
            service.create_soldier(
                military_number="12345", full_name="",
                battalion="1st BN", company="A Co", group_id=group.id,
            )

    def test_create_soldier_invalid_number(self, db, group):
        service = SoldierService()
        with pytest.raises(FieldValidationError):
            service.create_soldier(
                military_number="", full_name="John",
                battalion="1st BN", company="A Co", group_id=group.id,
            )

    def test_create_soldier_missing_battalion(self, db, group):
        service = SoldierService()
        with pytest.raises(FieldValidationError, match="Battalion"):
            service.create_soldier(
                military_number="12345", full_name="John",
                battalion="", company="A Co", group_id=group.id,
            )

    def test_get_by_id_success(self, db, group):
        service = SoldierService()
        created = service.create_soldier(
            military_number="12345", full_name="John Smith",
            battalion="1st BN", company="A Co", group_id=group.id,
        )
        fetched = service.get_by_id(created.id)
        assert fetched.id == created.id

    def test_get_by_id_not_found(self, db):
        service = SoldierService()
        with pytest.raises(EntityNotFoundError):
            service.get_by_id(uuid.uuid4())

    def test_list_all(self, db, group):
        service = SoldierService()
        service.create_soldier(
            military_number="111", full_name="Alice",
            battalion="1st BN", company="A Co", group_id=group.id,
        )
        result = service.list_all()
        assert result["total"] == 1
        assert result["soldiers"][0]["full_name"] == "Alice"

    def test_list_all_search(self, db, group):
        service = SoldierService()
        service.create_soldier(
            military_number="111", full_name="Alice Smith",
            battalion="1st BN", company="A Co", group_id=group.id,
        )
        service.create_soldier(
            military_number="222", full_name="Bob Jones",
            battalion="2nd BN", company="B Co", group_id=group.id,
        )
        result = service.list_all(search="Alice")
        assert result["total"] == 1

    def test_list_all_filter_by_group(self, db, group):
        from app.models.group import Group
        from app.extensions.database import db as _db
        g2 = Group(name="Group Two")
        _db.session.add(g2)
        _db.session.flush()

        service = SoldierService()
        service.create_soldier(
            military_number="111", full_name="Alice",
            battalion="1st BN", company="A Co", group_id=group.id,
        )
        service.create_soldier(
            military_number="222", full_name="Bob",
            battalion="2nd BN", company="B Co", group_id=g2.id,
        )
        result = service.list_all(group_id=group.id)
        assert result["total"] == 1
        assert result["soldiers"][0]["full_name"] == "Alice"

    def test_list_all_pagination(self, db, group):
        service = SoldierService()
        for i in range(30):
            service.create_soldier(
                military_number=f"{i:05d}", full_name=f"Soldier {i:03d}",
                battalion="1st BN", company="A Co", group_id=group.id,
            )
        page1 = service.list_all(page=1, per_page=10)
        assert len(page1["soldiers"]) == 10
        assert page1["total"] == 30
        assert page1["pages"] == 3

    def test_update_soldier_full(self, db, group):
        from app.models.group import Group
        from app.extensions.database import db as _db
        g2 = Group(name="Group Two")
        _db.session.add(g2)
        _db.session.flush()

        service = SoldierService()
        created = service.create_soldier(
            military_number="111", full_name="Alice",
            battalion="1st BN", company="A Co", group_id=group.id,
        )
        updated = service.update_soldier(
            soldier_id=created.id,
            military_number="999",
            full_name="Alice Updated",
            battalion="3rd BN",
            company="C Co",
            group_id=g2.id,
        )
        assert updated.military_number == "999"
        assert updated.full_name == "Alice Updated"
        assert updated.battalion == "3rd BN"

    def test_update_soldier_duplicate_number(self, db, group):
        service = SoldierService()
        service.create_soldier(
            military_number="111", full_name="Alice",
            battalion="1st BN", company="A Co", group_id=group.id,
        )
        s2 = service.create_soldier(
            military_number="222", full_name="Bob",
            battalion="2nd BN", company="B Co", group_id=group.id,
        )
        with pytest.raises(DuplicateMilitaryNumberError):
            service.update_soldier(soldier_id=s2.id, military_number="111")

    def test_update_soldier_not_found(self, db):
        service = SoldierService()
        with pytest.raises(EntityNotFoundError):
            service.update_soldier(soldier_id=uuid.uuid4(), full_name="Ghost")

    def test_transfer_soldier(self, db, group):
        from app.models.group import Group
        from app.extensions.database import db as _db
        g2 = Group(name="Target Group")
        _db.session.add(g2)
        _db.session.flush()

        service = SoldierService()
        created = service.create_soldier(
            military_number="111", full_name="Alice",
            battalion="1st BN", company="A Co", group_id=group.id,
        )
        transferred = service.transfer_soldier(created.id, g2.id)
        assert transferred.group_id == g2.id

    def test_transfer_soldier_not_found(self, db):
        service = SoldierService()
        with pytest.raises(EntityNotFoundError):
            service.transfer_soldier(uuid.uuid4(), uuid.uuid4())

    def test_deactivate_soldier(self, db, group):
        service = SoldierService()
        created = service.create_soldier(
            military_number="111", full_name="Alice",
            battalion="1st BN", company="A Co", group_id=group.id,
        )
        result = service.deactivate_soldier(created.id)
        assert result is True

        with pytest.raises(EntityNotFoundError):
            service.get_by_id(created.id)

    def test_deactivate_already_inactive(self, db, group):
        service = SoldierService()
        created = service.create_soldier(
            military_number="111", full_name="Alice",
            battalion="1st BN", company="A Co", group_id=group.id,
        )
        service.deactivate_soldier(created.id)
        with pytest.raises(EntityNotFoundError):
            service.deactivate_soldier(created.id)

    def test_list_by_group(self, db, group):
        service = SoldierService()
        service.create_soldier(
            military_number="111", full_name="Alice",
            battalion="1st BN", company="A Co", group_id=group.id,
        )
        result = service.list_by_group(group_id=group.id)
        assert len(result) == 1
        assert result[0]["full_name"] == "Alice"

    def test_list_by_group_empty(self, db, group):
        service = SoldierService()
        result = service.list_by_group(group_id=group.id)
        assert result == []
