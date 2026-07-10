import uuid

import pytest
from flask import session

from app.extensions.bcrypt import bcrypt


def _login_admin(client, admin_email, admin_password):
    client.post(
        "/auth/login/admin",
        data={"email": admin_email, "password": admin_password},
    )


class TestListGroups:
    def test_list_groups_requires_auth(self, client):
        response = client.get("/groups/")
        assert response.status_code in (302, 401, 403)

    def test_list_groups_empty(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/groups/")
        assert response.status_code == 200
        assert "لم يتم إنشاء أي مجموعات بعد".encode('utf-8') in response.data or "المجموعات".encode('utf-8') in response.data

    def test_list_groups_with_data(self, client, admin_user, admin_email, admin_password, db):
        from app.models.group import Group
        db.session.add(Group(name="Alpha Company", description="First group"))
        db.session.add(Group(name="Bravo Company", description="Second group"))
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.get("/groups/")
        assert response.status_code == 200
        assert b"Alpha Company" in response.data
        assert b"Bravo Company" in response.data

    def test_list_groups_search(self, client, admin_user, admin_email, admin_password, db):
        from app.models.group import Group
        db.session.add(Group(name="Alpha Company"))
        db.session.add(Group(name="Bravo Company"))
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.get("/groups/?search=Alpha")
        assert response.status_code == 200
        assert b"Alpha Company" in response.data
        assert b"Bravo Company" not in response.data

    def test_list_groups_pagination(self, client, admin_user, admin_email, admin_password, db):
        from app.models.group import Group
        for i in range(12):
            db.session.add(Group(name=f"Group {i:03d}"))
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.get("/groups/?page=2&per_page=5")
        assert response.status_code == 200

    def test_list_groups_sorting(self, client, admin_user, admin_email, admin_password, db):
        from app.models.group import Group
        db.session.add(Group(name="Zulu Group"))
        db.session.add(Group(name="Alpha Group"))
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.get("/groups/?sort_by=name&sort_order=asc")
        assert response.status_code == 200
        assert response.data.find(b"Alpha Group") < response.data.find(b"Zulu Group")


class TestCreateGroup:
    def test_create_get(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/groups/create")
        assert response.status_code == 200

    def test_create_post_success(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.post(
            "/groups/create",
            data={"name": "New Group", "description": "A brand new group"},
        )
        assert response.status_code == 302

        response = client.get("/groups/")
        assert b"New Group" in response.data

    def test_create_post_empty_name(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.post(
            "/groups/create",
            data={"name": "", "description": ""},
        )
        assert response.status_code == 400

    def test_create_post_duplicate(self, client, admin_user, admin_email, admin_password, db):
        from app.models.group import Group
        db.session.add(Group(name="Alpha Company"))
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.post(
            "/groups/create",
            data={"name": "Alpha Company"},
        )
        assert response.status_code in (200, 400)
        assert b"already exists" in response.data.lower() or b"error" in response.data.lower()


class TestEditGroup:
    def test_edit_get(self, client, admin_user, admin_email, admin_password, db):
        from app.models.group import Group
        g = Group(name="Original Group")
        db.session.add(g)
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.get(f"/groups/{g.id}/edit")
        assert response.status_code == 200
        assert b"Original Group" in response.data

    def test_edit_get_not_found(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get(f"/groups/{uuid.uuid4()}/edit")
        assert response.status_code == 302

    def test_edit_post_success(self, client, admin_user, admin_email, admin_password, db):
        from app.models.group import Group
        g = Group(name="Original Group")
        db.session.add(g)
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.post(
            f"/groups/{g.id}/edit",
            data={"name": "Updated Group", "description": "Updated desc"},
        )
        assert response.status_code == 302

        response = client.get("/groups/")
        assert b"Updated Group" in response.data

    def test_edit_post_duplicate_name(self, client, admin_user, admin_email, admin_password, db):
        from app.models.group import Group
        db.session.add(Group(name="Alpha Company"))
        g2 = Group(name="Bravo Company")
        db.session.add(g2)
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.post(
            f"/groups/{g2.id}/edit",
            data={"name": "Alpha Company"},
        )
        assert response.status_code in (200, 400)


class TestDeleteGroup:
    def test_delete_post_success(self, client, admin_user, admin_email, admin_password, db):
        from app.models.group import Group
        g = Group(name="To Delete")
        db.session.add(g)
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.post(f"/groups/{g.id}/delete")
        assert response.status_code == 302

        response = client.get("/groups/")
        assert b"To Delete" not in response.data

    def test_delete_post_not_found(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.post(f"/groups/{uuid.uuid4()}/delete")
        assert response.status_code == 302

    def test_delete_post_with_soldiers_fails(self, client, admin_user, admin_email, admin_password, db, group):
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

        _login_admin(client, admin_email, admin_password)
        response = client.post(f"/groups/{group.id}/delete")
        assert response.status_code == 302


class TestAuthorization:
    def test_leader_cannot_access_groups(self, client, leader_user, leader_pin):
        client.post(
            "/auth/login/leader",
            data={"pin": leader_pin},
        )
        response = client.get("/groups/")
        assert response.status_code in (302, 403)

    def test_unauthenticated_redirected(self, client):
        response = client.get("/groups/")
        assert response.status_code in (302, 401, 403)
