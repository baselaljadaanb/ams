import uuid
from datetime import date, timedelta

import pytest


def _login_leader(client, leader_user, leader_pin):
    client.post("/auth/login/leader", data={"pin": leader_pin})


def _login_admin(client, admin_email, admin_password):
    client.post("/auth/login/admin", data={"email": admin_email, "password": admin_password})


class TestRecordAttendance:
    def test_record_get_requires_leader(self, client):
        response = client.get("/attendance/record")
        assert response.status_code in (302, 403)

    def test_record_get_success(self, client, leader_user, leader_pin, db):
        from app.models.soldier import Soldier
        g = leader_user.group
        s = Soldier(military_number="111", full_name="Soldier 1", battalion="1st BN", company="A Co", group_id=g.id)
        db.session.add(s)
        db.session.flush()

        _login_leader(client, leader_user, leader_pin)
        response = client.get("/attendance/record")
        assert response.status_code == 200
        assert b"Soldier 1" in response.data

    def test_record_post_success(self, client, leader_user, leader_pin, db):
        from app.models.soldier import Soldier
        g = leader_user.group
        s = Soldier(military_number="111", full_name="Soldier 1", battalion="1st BN", company="A Co", group_id=g.id)
        db.session.add(s)
        db.session.flush()

        _login_leader(client, leader_user, leader_pin)
        response = client.post("/attendance/record", data={
            "soldier_ids": [str(s.id)],
            "statuses": ["present"],
            "justifications": [""],
        }, follow_redirects=True)
        assert response.status_code == 200


class TestHistory:
    def test_history_requires_auth(self, client):
        response = client.get("/attendance/history")
        assert response.status_code in (302, 403)

    def test_history_leader(self, client, leader_user, leader_pin, db):
        from app.models.soldier import Soldier
        from app.models.attendance_record import AttendanceRecord
        g = leader_user.group
        s = Soldier(military_number="111", full_name="Soldier 1", battalion="1st BN", company="A Co", group_id=g.id)
        db.session.add(s)
        db.session.flush()
        db.session.add(AttendanceRecord(
            soldier_id=s.id, attendance_date=date.today(), status="present",
            group_id_snapshot=g.id, group_name_snapshot=g.name,
            recorded_by_leader_id=leader_user.id,
        ))
        db.session.flush()

        _login_leader(client, leader_user, leader_pin)
        response = client.get("/attendance/history")
        assert response.status_code == 200


class TestAdminHistory:
    def test_admin_history_requires_admin(self, client):
        response = client.get("/attendance/admin/history")
        assert response.status_code in (302, 403)

    def test_admin_history_success(self, client, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/attendance/admin/history")
        assert response.status_code == 200

    def test_admin_history_with_data(self, client, admin_user, admin_email, admin_password, db):
        from app.models.group import Group
        from app.models.soldier import Soldier
        from app.models.leader import Leader
        from app.models.attendance_record import AttendanceRecord
        from app.extensions.bcrypt import bcrypt

        g = Group(name="Test Group")
        db.session.add(g)
        db.session.flush()
        s = Soldier(military_number="111", full_name="Soldier 1", battalion="1st BN", company="A Co", group_id=g.id)
        db.session.add(s)
        l = Leader(full_name="Leader", pin_hash=bcrypt.generate_password_hash("1234").decode(), group_id=g.id)
        db.session.add(l)
        db.session.flush()
        db.session.add(AttendanceRecord(
            soldier_id=s.id, attendance_date=date.today(), status="present",
            group_id_snapshot=g.id, group_name_snapshot=g.name,
            recorded_by_leader_id=l.id,
        ))
        db.session.flush()

        _login_admin(client, admin_email, admin_password)
        response = client.get("/attendance/admin/history")
        assert response.status_code == 200
        assert b"Soldier 1" in response.data
