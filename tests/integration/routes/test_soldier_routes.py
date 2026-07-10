import uuid

import pytest
from flask import session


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


class TestListSoldiers:
    def test_list_requires_auth(self, client):
        response = client.get("/soldiers/")
        assert response.status_code in (302, 401, 403)

    def test_list_empty(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/soldiers/")
        assert response.status_code == 200

    def test_list_with_data(self, client, admin_user, admin_email, admin_password, db):
        from app.models.soldier import Soldier
        g = _make_group(db, "G")
        db.session.add(Soldier(military_number="111", full_name="Alice", battalion="1st BN", company="A Co", group_id=g.id))
        db.session.add(Soldier(military_number="222", full_name="Bob", battalion="2nd BN", company="B Co", group_id=g.id))
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.get("/soldiers/")
        assert response.status_code == 200
        assert b"Alice" in response.data
        assert b"Bob" in response.data

    def test_list_search(self, client, admin_user, admin_email, admin_password, db):
        from app.models.soldier import Soldier
        g = _make_group(db)
        db.session.add(Soldier(military_number="111", full_name="Alice", battalion="1st BN", company="A Co", group_id=g.id))
        db.session.add(Soldier(military_number="222", full_name="Bob", battalion="2nd BN", company="B Co", group_id=g.id))
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.get("/soldiers/?search=Alice")
        assert b"Bob" not in response.data

    def test_list_filter_by_group(self, client, admin_user, admin_email, admin_password, db):
        from app.models.soldier import Soldier
        from app.models.group import Group
        g1 = Group(name="Alpha G"); g2 = Group(name="Bravo G")
        db.session.add_all([g1, g2])
        db.session.flush()
        db.session.add(Soldier(military_number="111", full_name="Alice", battalion="1st BN", company="A Co", group_id=g1.id))
        db.session.add(Soldier(military_number="222", full_name="Bob", battalion="2nd BN", company="B Co", group_id=g2.id))
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.get(f"/soldiers/?group_id={g1.id}")
        assert b"Alice" in response.data
        assert b"Bob" not in response.data


class TestCreateSoldier:
    def test_create_get(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/soldiers/create")
        assert response.status_code == 200

    def test_create_post_success(self, client, admin_user, admin_email, admin_password, db):
        g = _make_group(db)
        _login_admin(client, admin_email, admin_password)
        response = client.post("/soldiers/create", data={
            "military_number": "12345", "full_name": "New Soldier",
            "battalion": "1st BN", "company": "A Co", "group_id": str(g.id),
        })
        assert response.status_code == 302
        response = client.get("/soldiers/")
        assert b"New Soldier" in response.data

    def test_create_post_empty_number(self, client, admin_user, admin_email, admin_password, db):
        g = _make_group(db)
        _login_admin(client, admin_email, admin_password)
        response = client.post("/soldiers/create", data={
            "military_number": "", "full_name": "New",
            "battalion": "1st BN", "company": "A Co", "group_id": str(g.id),
        })
        assert response.status_code == 400

    def test_create_post_duplicate_number(self, client, admin_user, admin_email, admin_password, db):
        from app.models.soldier import Soldier
        g = _make_group(db)
        db.session.add(Soldier(military_number="12345", full_name="Existing", battalion="1st BN", company="A Co", group_id=g.id))
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.post("/soldiers/create", data={
            "military_number": "12345", "full_name": "New",
            "battalion": "1st BN", "company": "A Co", "group_id": str(g.id),
        })
        assert response.status_code == 400


class TestEditSoldier:
    def test_edit_get(self, client, admin_user, admin_email, admin_password, db):
        from app.models.soldier import Soldier
        g = _make_group(db)
        s = Soldier(military_number="111", full_name="Original", battalion="1st BN", company="A Co", group_id=g.id)
        db.session.add(s)
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.get(f"/soldiers/{s.id}/edit")
        assert response.status_code == 200
        assert b"Original" in response.data

    def test_edit_post_success(self, client, admin_user, admin_email, admin_password, db):
        from app.models.soldier import Soldier
        g = _make_group(db)
        s = Soldier(military_number="111", full_name="Original", battalion="1st BN", company="A Co", group_id=g.id)
        db.session.add(s)
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.post(f"/soldiers/{s.id}/edit", data={
            "military_number": "999", "full_name": "Updated",
            "battalion": "2nd BN", "company": "B Co", "group_id": str(g.id),
        })
        assert response.status_code == 302
        response = client.get("/soldiers/")
        assert b"Updated" in response.data


class TestTransfer:
    def test_transfer_get(self, client, admin_user, admin_email, admin_password, db):
        from app.models.soldier import Soldier
        g = _make_group(db, "Source")
        s = Soldier(military_number="111", full_name="Transfer Me", battalion="1st BN", company="A Co", group_id=g.id)
        db.session.add(s)
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.get(f"/soldiers/{s.id}/transfer")
        assert response.status_code == 200

    def test_transfer_post_success(self, client, admin_user, admin_email, admin_password, db):
        from app.models.soldier import Soldier
        from app.models.group import Group
        g1 = Group(name="Source"); g2 = Group(name="Target")
        db.session.add_all([g1, g2])
        db.session.flush()
        s = Soldier(military_number="111", full_name="Transfer Me", battalion="1st BN", company="A Co", group_id=g1.id)
        db.session.add(s)
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.post(f"/soldiers/{s.id}/transfer", data={"new_group_id": str(g2.id)})
        assert response.status_code == 302


class TestDeactivate:
    def test_deactivate_post(self, client, admin_user, admin_email, admin_password, db):
        from app.models.soldier import Soldier
        g = _make_group(db)
        s = Soldier(military_number="111", full_name="To Delete", battalion="1st BN", company="A Co", group_id=g.id)
        db.session.add(s)
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.post(f"/soldiers/{s.id}/deactivate")
        assert response.status_code == 302


class TestAuthorization:
    def test_leader_cannot_access(self, client, leader_user, leader_pin):
        client.post("/auth/login/leader", data={"pin": leader_pin})
        response = client.get("/soldiers/")
        assert response.status_code in (302, 403)

    def test_unauthenticated_redirected(self, client):
        response = client.get("/soldiers/")
        assert response.status_code in (302, 401, 403)
