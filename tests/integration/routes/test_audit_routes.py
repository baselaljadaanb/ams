import uuid

import pytest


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


class TestAuditRequiresAuth:
    def test_unauthenticated_redirects(self, client):
        response = client.get("/audit/")
        assert response.status_code in (302, 401, 403)


class TestAuditBlocksLeader:
    def test_leader_gets_403(self, client, leader_user, leader_pin):
        client.post("/auth/login/leader", data={"pin": leader_pin})
        response = client.get("/audit/")
        assert response.status_code in (302, 403)


class TestAuditAllowsAdmin:
    def test_admin_gets_200(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/audit/")
        assert response.status_code == 200
        assert "سجل التدقيق".encode('utf-8') in response.data


class TestAuditEmptyState:
    def test_shows_empty_message(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/audit/")
        assert response.status_code == 200
        assert "لا توجد إدخالات في سجل التدقيق.".encode('utf-8') in response.data


class TestAuditShowsLoggedActions:
    def test_logs_appear_after_creating_leader(self, client, admin_user, admin_email, admin_password, db):
        g = _make_group(db, "Audit Group")
        _login_admin(client, admin_email, admin_password)

        response = client.post(
            "/leaders/create",
            data={"full_name": "Audit Leader", "pin": "1234", "group_id": str(g.id)},
        )
        assert response.status_code == 302

        response = client.get("/audit/")
        assert response.status_code == 200
        assert b"Audit Leader" in response.data
        assert b"leader" in response.data.lower()

    def test_logs_appear_after_creating_group(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)

        response = client.post(
            "/groups/create",
            data={"name": "Audit Test Group", "description": "test"},
        )
        assert response.status_code == 302

        response = client.get("/audit/")
        assert response.status_code == 200
        assert b"Audit Test Group" in response.data


class TestAuditFiltersByActionType:
    def test_filter_added(self, client, admin_user, admin_email, admin_password, db):
        g = _make_group(db, "Filter Group")
        _login_admin(client, admin_email, admin_password)

        client.post(
            "/leaders/create",
            data={"full_name": "Filter Leader", "pin": "1234", "group_id": str(g.id)},
        )

        response = client.get("/audit/?action_type=added")
        assert response.status_code == 200
        assert b"Filter Leader" in response.data

    def test_filter_by_entity_type(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)

        client.post(
            "/groups/create",
            data={"name": "Entity Filter Group"},
        )

        response = client.get("/audit/?entity_type=group")
        assert response.status_code == 200
        assert b"Entity Filter Group" in response.data


class TestAuditPagination:
    def test_pagination_controls(self, client, admin_user, admin_email, admin_password, db):
        _login_admin(client, admin_email, admin_password)

        for i in range(30):
            client.post(
                "/groups/create",
                data={"name": f"Pagination Group {i:03d}"},
            )

        response = client.get("/audit/?page=2")
        assert response.status_code == 200
        assert "الصفحة".encode('utf-8') in response.data

    def test_page1_and_page2_different(self, client, admin_user, admin_email, admin_password, db):
        _login_admin(client, admin_email, admin_password)

        for i in range(30):
            client.post(
                "/groups/create",
                data={"name": f"Diff Group {i:03d}"},
            )

        page1 = client.get("/audit/?page=1")
        page2 = client.get("/audit/?page=2")
        assert page1.data != page2.data
