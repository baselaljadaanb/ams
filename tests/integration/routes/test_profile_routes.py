import uuid

import pytest
from flask import session

from app.extensions.bcrypt import bcrypt


def _login_admin(client, admin_email, admin_password):
    client.post("/auth/login/admin", data={"email": admin_email, "password": admin_password})


def _login_leader(client, leader_user, leader_pin):
    client.post("/auth/login/leader", data={"pin": leader_pin})


class TestProfileView:
    def test_view_requires_auth(self, client):
        response = client.get("/profile/")
        assert response.status_code in (302, 403)

    def test_view_admin(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/profile/")
        assert response.status_code == 200
        assert "الملف الشخصي".encode('utf-8') in response.data
        assert b"admin" in response.data.lower()

    def test_view_leader(self, client, leader_user, leader_pin):
        _login_leader(client, leader_user, leader_pin)
        response = client.get("/profile/")
        assert response.status_code == 200
        assert "الملف الشخصي".encode('utf-8') in response.data


class TestProfileEdit:
    def test_edit_requires_auth(self, client):
        response = client.get("/profile/edit")
        assert response.status_code in (302, 403)

    def test_edit_get_admin(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/profile/edit")
        assert response.status_code == 200
        assert "تعديل الملف الشخصي".encode('utf-8') in response.data
        assert "حفظ التغييرات".encode('utf-8') in response.data

    def test_edit_get_leader(self, client, leader_user, leader_pin):
        _login_leader(client, leader_user, leader_pin)
        response = client.get("/profile/edit")
        assert response.status_code == 200
        assert "تعديل الملف الشخصي".encode('utf-8') in response.data

    def test_edit_post_admin(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.post("/profile/edit", data={"full_name": "Updated Admin"}, follow_redirects=True)
        assert response.status_code == 200
        assert b"Profile updated successfully" in response.data

    def test_edit_post_leader(self, client, leader_user, leader_pin):
        _login_leader(client, leader_user, leader_pin)
        response = client.post("/profile/edit", data={"full_name": "Updated Leader"}, follow_redirects=True)
        assert response.status_code == 200
        assert b"Profile updated successfully" in response.data

    def test_edit_post_empty_name(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.post("/profile/edit", data={"full_name": ""})
        assert response.status_code == 400


class TestProfileChangePassword:
    def test_change_password_requires_auth(self, client):
        response = client.get("/profile/change-password")
        assert response.status_code in (302, 403)

    def test_change_password_get_admin(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/profile/change-password")
        assert response.status_code == 200
        assert "تغيير كلمة المرور".encode('utf-8') in response.data

    def test_change_password_get_leader(self, client, leader_user, leader_pin):
        _login_leader(client, leader_user, leader_pin)
        response = client.get("/profile/change-password")
        assert response.status_code == 200
        assert "تغيير الرقم السري".encode('utf-8') in response.data

    def test_change_password_post_admin(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.post("/profile/change-password", data={
            "current_password": admin_password,
            "new_password": "newpass123",
            "confirm_password": "newpass123",
        }, follow_redirects=True)
        assert response.status_code == 200
        assert b"Password changed successfully" in response.data

    def test_change_password_wrong_current(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.post("/profile/change-password", data={
            "current_password": "wrongpass",
            "new_password": "newpass123",
            "confirm_password": "newpass123",
        })
        assert response.status_code == 400

    def test_change_pin_post_leader(self, client, leader_user, leader_pin):
        _login_leader(client, leader_user, leader_pin)
        response = client.post("/profile/change-password", data={
            "new_pin": "5678",
            "confirm_pin": "5678",
        }, follow_redirects=True)
        assert response.status_code == 200
        assert b"PIN changed successfully" in response.data

    def test_change_pin_mismatch(self, client, leader_user, leader_pin):
        _login_leader(client, leader_user, leader_pin)
        response = client.post("/profile/change-password", data={
            "new_pin": "1234",
            "confirm_pin": "5678",
        })
        assert response.status_code == 400
