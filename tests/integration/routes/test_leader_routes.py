import uuid

import pytest
from flask import session

from app.extensions.bcrypt import bcrypt


def _login_admin(client, admin_email, admin_password):
    client.post(
        "/auth/login/admin",
        data={"email": admin_email, "password": admin_password},
    )


def _make_group(db, name="Test Group"):
    from app.models.group import Group
    g = Group(name=name)
    db.session.add(g)
    db.session.flush()
    return g


class TestListLeaders:
    def test_list_requires_auth(self, client):
        response = client.get("/leaders/")
        assert response.status_code in (302, 401, 403)

    def test_list_empty(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/leaders/")
        assert response.status_code == 200

    def test_list_with_data(self, client, admin_user, admin_email, admin_password, db):
        from app.models.leader import Leader
        g1 = _make_group(db, "Group A")
        g2 = _make_group(db, "Group B")
        l1 = Leader(full_name="Alice", pin_hash=bcrypt.generate_password_hash("1111").decode("utf-8"), group_id=g1.id, is_active=True)
        l2 = Leader(full_name="Bob", pin_hash=bcrypt.generate_password_hash("2222").decode("utf-8"), group_id=g2.id, is_active=True)
        db.session.add_all([l1, l2])
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.get("/leaders/")
        assert response.status_code == 200
        assert b"Alice" in response.data
        assert b"Bob" in response.data

    def test_list_search(self, client, admin_user, admin_email, admin_password, db):
        from app.models.leader import Leader
        g1 = _make_group(db, "Group A")
        g2 = _make_group(db, "Group B")
        db.session.add(Leader(full_name="Alice Smith", pin_hash="hash1", group_id=g1.id, is_active=True))
        db.session.add(Leader(full_name="Bob Jones", pin_hash="hash2", group_id=g2.id, is_active=True))
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.get("/leaders/?search=Alice")
        assert b"Bob Jones" not in response.data

    def test_list_pagination(self, client, admin_user, admin_email, admin_password, db):
        from app.models.leader import Leader
        from app.models.group import Group
        groups = []
        for i in range(12):
            g = Group(name=f"Group {i:03d}")
            db.session.add(g)
            groups.append(g)
        db.session.flush()

        for i in range(12):
            db.session.add(Leader(full_name=f"Leader {i:03d}", pin_hash="hash", group_id=groups[i].id, is_active=True))
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.get("/leaders/?page=2")
        assert response.status_code == 200


class TestCreateLeader:
    def test_create_get(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/leaders/create")
        assert response.status_code == 200

    def test_create_post_success(self, client, admin_user, admin_email, admin_password, db):
        g = _make_group(db, "New Group")
        _login_admin(client, admin_email, admin_password)
        response = client.post(
            "/leaders/create",
            data={"full_name": "New Leader", "pin": "1234", "group_id": str(g.id)},
        )
        assert response.status_code == 302

        response = client.get("/leaders/")
        assert b"New Leader" in response.data

    def test_create_post_empty_name(self, client, admin_user, admin_email, admin_password, db):
        g = _make_group(db)
        _login_admin(client, admin_email, admin_password)
        response = client.post(
            "/leaders/create",
            data={"full_name": "", "pin": "1234", "group_id": str(g.id)},
        )
        assert response.status_code == 400

    def test_create_post_invalid_pin(self, client, admin_user, admin_email, admin_password, db):
        g = _make_group(db)
        _login_admin(client, admin_email, admin_password)
        response = client.post(
            "/leaders/create",
            data={"full_name": "New Leader", "pin": "abc", "group_id": str(g.id)},
        )
        assert response.status_code == 400

    def test_create_post_no_group(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.post(
            "/leaders/create",
            data={"full_name": "New Leader", "pin": "1234", "group_id": ""},
        )
        assert response.status_code == 400

    def test_create_post_duplicate_group(self, client, admin_user, admin_email, admin_password, db):
        from app.models.leader import Leader
        g = _make_group(db)
        db.session.add(Leader(full_name="Existing", pin_hash="hash", group_id=g.id, is_active=True))
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.post(
            "/leaders/create",
            data={"full_name": "New Leader", "pin": "1234", "group_id": str(g.id)},
        )
        assert response.status_code == 400


class TestEditLeader:
    def test_edit_get(self, client, admin_user, admin_email, admin_password, db):
        from app.models.leader import Leader
        g = _make_group(db, "Edit Group")
        l = Leader(full_name="Original", pin_hash="hash", group_id=g.id, is_active=True)
        db.session.add(l)
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.get(f"/leaders/{l.id}/edit")
        assert response.status_code == 200
        assert b"Original" in response.data

    def test_edit_get_not_found(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get(f"/leaders/{uuid.uuid4()}/edit")
        assert response.status_code == 302

    def test_edit_post_success(self, client, admin_user, admin_email, admin_password, db):
        from app.models.leader import Leader
        g = _make_group(db, "Edit Group")
        l = Leader(full_name="Original", pin_hash="hash", group_id=g.id, is_active=True)
        db.session.add(l)
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.post(
            f"/leaders/{l.id}/edit",
            data={"full_name": "Updated", "group_id": str(g.id)},
        )
        assert response.status_code == 302

        response = client.get("/leaders/")
        assert b"Updated" in response.data


class TestChangePin:
    def test_change_pin_get(self, client, admin_user, admin_email, admin_password, db):
        from app.models.leader import Leader
        g = _make_group(db)
        l = Leader(full_name="Test", pin_hash="hash", group_id=g.id, is_active=True)
        db.session.add(l)
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.get(f"/leaders/{l.id}/change-pin")
        assert response.status_code == 200

    def test_change_pin_post_success(self, client, admin_user, admin_email, admin_password, db):
        from app.models.leader import Leader
        g = _make_group(db)
        l = Leader(full_name="Test", pin_hash="hash", group_id=g.id, is_active=True)
        db.session.add(l)
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.post(
            f"/leaders/{l.id}/change-pin",
            data={"new_pin": "5678", "confirm_pin": "5678"},
        )
        assert response.status_code == 302

    def test_change_pin_mismatch(self, client, admin_user, admin_email, admin_password, db):
        from app.models.leader import Leader
        g = _make_group(db)
        l = Leader(full_name="Test", pin_hash="hash", group_id=g.id, is_active=True)
        db.session.add(l)
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.post(
            f"/leaders/{l.id}/change-pin",
            data={"new_pin": "5678", "confirm_pin": "0000"},
        )
        assert response.status_code == 400

    def test_change_pin_invalid(self, client, admin_user, admin_email, admin_password, db):
        from app.models.leader import Leader
        g = _make_group(db)
        l = Leader(full_name="Test", pin_hash="hash", group_id=g.id, is_active=True)
        db.session.add(l)
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.post(
            f"/leaders/{l.id}/change-pin",
            data={"new_pin": "abc", "confirm_pin": "abc"},
        )
        assert response.status_code == 400


class TestDeactivate:
    def test_deactivate_post_success(self, client, admin_user, admin_email, admin_password, db):
        from app.models.leader import Leader
        g = _make_group(db)
        l = Leader(full_name="To Deactivate", pin_hash="hash", group_id=g.id, is_active=True)
        db.session.add(l)
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.post(f"/leaders/{l.id}/deactivate")
        assert response.status_code == 302

        response = client.get("/leaders/")
        assert b"To Deactivate" not in response.data or b"Inactive" in response.data

    def test_deactivate_not_found(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.post(f"/leaders/{uuid.uuid4()}/deactivate")
        assert response.status_code == 302


class TestAuthorization:
    def test_leader_cannot_access(self, client, leader_user, leader_pin):
        client.post("/auth/login/leader", data={"pin": leader_pin})
        response = client.get("/leaders/")
        assert response.status_code in (302, 403)

    def test_unauthenticated_redirected(self, client):
        response = client.get("/leaders/")
        assert response.status_code in (302, 401, 403)
