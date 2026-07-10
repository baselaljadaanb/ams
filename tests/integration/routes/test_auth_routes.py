import pytest
from flask import session


class TestAdminLogin:
    def test_admin_login_get(self, client):
        response = client.get("/auth/login/admin")
        assert response.status_code == 200
        assert b"Admin" in response.data or b"admin" in response.data

    def test_admin_login_post_success(self, client, admin_user, admin_email, admin_password):
        response = client.post(
            "/auth/login/admin",
            data={"email": admin_email, "password": admin_password},
        )
        assert response.status_code == 302

        with client:
            client.get("/")
            assert session.get("role") == "admin"

    def test_admin_login_post_wrong_password(self, client, admin_user, admin_email):
        response = client.post(
            "/auth/login/admin",
            data={"email": admin_email, "password": "wrongpass"},
        )
        assert response.status_code == 401

    def test_admin_login_post_wrong_email(self, client, admin_user, admin_password):
        response = client.post(
            "/auth/login/admin",
            data={"email": "wrong@test.local", "password": admin_password},
        )
        assert response.status_code == 401

    def test_admin_login_post_empty_email(self, client):
        response = client.post(
            "/auth/login/admin",
            data={"email": "", "password": "test123"},
        )
        assert response.status_code == 400

    def test_admin_login_post_empty_password(self, client, admin_email):
        response = client.post(
            "/auth/login/admin",
            data={"email": admin_email, "password": ""},
        )
        assert response.status_code == 400


class TestLeaderLogin:
    def test_leader_login_get(self, client):
        response = client.get("/auth/login/leader")
        assert response.status_code == 200

    def test_leader_login_post_success(self, client, leader_user, leader_pin, group):
        response = client.post(
            "/auth/login/leader",
            data={"pin": leader_pin},
        )
        assert response.status_code == 302

        with client:
            client.get("/")
            assert session.get("role") == "leader"
            assert session.get("group_id") == str(group.id)

    def test_leader_login_post_wrong_pin(self, client, leader_user):
        response = client.post(
            "/auth/login/leader",
            data={"pin": "9999"},
        )
        assert response.status_code == 401

    def test_leader_login_post_invalid_pin(self, client):
        response = client.post(
            "/auth/login/leader",
            data={"pin": "abc"},
        )
        assert response.status_code == 400

    def test_leader_login_post_empty_pin(self, client):
        response = client.post(
            "/auth/login/leader",
            data={"pin": ""},
        )
        assert response.status_code == 400


class TestLogout:
    @pytest.fixture(autouse=True)
    def _login_admin(self, client, admin_user, admin_email, admin_password):
        client.post(
            "/auth/login/admin",
            data={"email": admin_email, "password": admin_password},
        )
        yield

    def test_logout_post(self, client):
        response = client.post("/auth/logout")
        assert response.status_code == 302

        with client:
            client.get("/")
            assert session.get("role") in ("guest", None)

    def test_logout_clears_session(self, client):
        with client.session_transaction() as sess:
            sess["role"] = "admin"
            sess["full_name"] = "Test Admin"

        client.post("/auth/logout")

        with client.session_transaction() as sess:
            assert sess.get("role") is None
            assert sess.get("full_name") is None


class TestAuthorization:
    def test_leader_cannot_access_admin_pages(self, client, leader_user, leader_pin):
        client.post(
            "/auth/login/leader",
            data={"pin": leader_pin},
        )

        from app.middlewares.role_middleware import leader_required

        response = client.get("/auth/audit/")
        assert response.status_code == 404

    def test_admin_login_page_loads(self, client):
        response = client.get("/auth/login/admin")
        assert response.status_code == 200
        assert b"Admin Login" in response.data or b"admin" in response.data.lower()
