import uuid

import pytest

from app.exceptions.business_exceptions import GroupNotEmptyError
from app.exceptions.not_found_exceptions import EntityNotFoundError
from app.exceptions.validation_exceptions import FieldValidationError
from app.services.group_service import GroupService


class TestGroupService:
    def test_create_group_success(self, db):
        service = GroupService()
        group = service.create_group(name="Alpha Company", description="First company")

        assert group.name == "Alpha Company"
        assert group.description == "First company"
        assert group.id is not None
        assert group.deleted_at is None

    def test_create_group_default_description(self, db):
        service = GroupService()
        group = service.create_group(name="Bravo Company")

        assert group.name == "Bravo Company"
        assert group.description is None

    def test_create_group_duplicate_name(self, db):
        service = GroupService()
        service.create_group(name="Alpha Company")

        with pytest.raises(FieldValidationError, match="already exists"):
            service.create_group(name="Alpha Company")

    def test_create_group_invalid_name_empty(self, db):
        service = GroupService()
        with pytest.raises(FieldValidationError, match="required"):
            service.create_group(name="")

    def test_create_group_invalid_name_short(self, db):
        service = GroupService()
        with pytest.raises(FieldValidationError, match="at least 2"):
            service.create_group(name="A")

    def test_get_by_id_success(self, db):
        service = GroupService()
        created = service.create_group(name="Alpha Company")
        fetched = service.get_by_id(created.id)

        assert fetched.id == created.id
        assert fetched.name == "Alpha Company"

    def test_get_by_id_not_found(self, db):
        service = GroupService()
        with pytest.raises(EntityNotFoundError, match="not found"):
            service.get_by_id(uuid.uuid4())

    def test_update_group_success(self, db):
        service = GroupService()
        created = service.create_group(name="Alpha Company")
        updated = service.update_group(
            group_id=created.id,
            name="Alpha Company Updated",
            description="Updated description",
        )

        assert updated.name == "Alpha Company Updated"
        assert updated.description == "Updated description"

    def test_update_group_duplicate_name(self, db):
        service = GroupService()
        service.create_group(name="Alpha Company")
        group2 = service.create_group(name="Bravo Company")

        with pytest.raises(FieldValidationError, match="already exists"):
            service.update_group(group_id=group2.id, name="Alpha Company")

    def test_update_group_same_name_allowed(self, db):
        service = GroupService()
        created = service.create_group(name="Alpha Company")
        updated = service.update_group(group_id=created.id, name="Alpha Company")

        assert updated.name == "Alpha Company"

    def test_update_group_not_found(self, db):
        service = GroupService()
        with pytest.raises(EntityNotFoundError):
            service.update_group(group_id=uuid.uuid4(), name="Ghost Group")

    def test_delete_group_success(self, db):
        service = GroupService()
        created = service.create_group(name="Alpha Company")
        result = service.delete_group(created.id)

        assert result is True

        with pytest.raises(EntityNotFoundError):
            service.get_by_id(created.id)

    def test_delete_group_not_found(self, db):
        service = GroupService()
        with pytest.raises(EntityNotFoundError):
            service.delete_group(uuid.uuid4())

    def test_delete_group_with_soldiers_fails(self, db, group):
        service = GroupService()

        from app.models.soldier import Soldier
        soldier = Soldier(
            military_number="12345",
            full_name="Test Soldier",
            battalion="1st BN",
            company="A Co",
            group_id=group.id,
        )
        db.session.add(soldier)
        db.session.flush()

        with pytest.raises(GroupNotEmptyError):
            service.delete_group(group.id)

    def test_list_all_empty(self, db):
        service = GroupService()
        result = service.list_all()

        assert result["total"] == 0
        assert result["groups"] == []
        assert result["page"] == 1

    def test_list_all_with_groups(self, db):
        service = GroupService()
        service.create_group(name="Charlie")
        service.create_group(name="Alpha")
        service.create_group(name="Bravo")

        result = service.list_all(sort_by="name", sort_order="asc")

        assert result["total"] == 3
        assert result["groups"][0]["name"] == "Alpha"
        assert result["groups"][1]["name"] == "Bravo"
        assert result["groups"][2]["name"] == "Charlie"

    def test_list_all_search(self, db):
        service = GroupService()
        service.create_group(name="Alpha Company")
        service.create_group(name="Bravo Company")
        service.create_group(name="Charlie Unit")

        result = service.list_all(search="Company")

        assert result["total"] == 2
        assert all("Company" in g["name"] for g in result["groups"])

    def test_list_all_pagination(self, db):
        service = GroupService()
        for i in range(15):
            service.create_group(name=f"Group {i:03d}")

        page1 = service.list_all(page=1, per_page=5)
        assert len(page1["groups"]) == 5
        assert page1["total"] == 15
        assert page1["pages"] == 3
        assert page1["page"] == 1

        page2 = service.list_all(page=2, per_page=5)
        assert len(page2["groups"]) == 5
        assert page2["page"] == 2

        page3 = service.list_all(page=3, per_page=5)
        assert len(page3["groups"]) == 5

    def test_list_all_descending(self, db):
        service = GroupService()
        service.create_group(name="Alpha")
        service.create_group(name="Bravo")

        result = service.list_all(sort_by="name", sort_order="desc")

        assert result["groups"][0]["name"] == "Bravo"
        assert result["groups"][1]["name"] == "Alpha"

    def test_list_all_invalid_sort_falls_back(self, db):
        service = GroupService()
        service.create_group(name="Alpha")

        result = service.list_all(sort_by="invalid_field")
        assert result["total"] >= 1

    def test_name_exists(self, db):
        service = GroupService()
        service.create_group(name="Alpha")

        assert service.name_exists("Alpha") is True
        assert service.name_exists("Bravo") is False

    def test_get_by_name(self, db):
        service = GroupService()
        service.create_group(name="Alpha")

        group = service.get_by_name("Alpha")
        assert group is not None
        assert group.name == "Alpha"

        assert service.get_by_name("Bravo") is None

    def test_list_available_for_leader(self, db):
        service = GroupService()
        g1 = service.create_group(name="Alpha")
        service.create_group(name="Bravo")

        from app.extensions.bcrypt import bcrypt
        from app.models.leader import Leader
        from app.extensions.database import db

        leader = Leader(
            full_name="Test Leader",
            pin_hash=bcrypt.generate_password_hash("1234").decode("utf-8"),
            group_id=g1.id,
            is_active=True,
        )
        db.session.add(leader)
        db.session.flush()

        available = service.list_available_for_leader()
        assert len(available) == 1
        assert available[0].name == "Bravo"
