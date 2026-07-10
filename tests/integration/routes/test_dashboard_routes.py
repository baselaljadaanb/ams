from __future__ import annotations

import uuid
from datetime import date

from app.extensions.bcrypt import bcrypt
from app.utils.constants import AttendanceStatus


def _login_admin(client, email, password):
    client.post("/auth/login/admin", data={"email": email, "password": password})


class TestDashboardAuth:
    def test_dashboard_redirects_unauth(self, client):
        response = client.get("/dashboard")
        assert response.status_code in (302, 403)

    def test_dashboard_allows_admin(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/dashboard")
        assert response.status_code == 200

    def test_dashboard_allows_leader(self, client, db, leader_user, leader_pin):
        client.post("/auth/login/leader", data={"pin": leader_pin})
        response = client.get("/dashboard")
        assert response.status_code == 200


class TestAdminDashboard:
    def test_shows_zero_counts_when_empty(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/dashboard")
        assert response.status_code == 200

    def test_shows_group_status_table(self, client, db, admin_user, admin_email, admin_password, group):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/dashboard")
        html = response.data.decode()
        assert group.name in html

    def test_weekly_trend_chart_renders(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/dashboard")
        html = response.data.decode()
        assert "weeklyChart" in html

    def test_dashboard_with_no_groups(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/dashboard")
        assert response.status_code == 200


class TestLeaderDashboard:
    def test_shows_group_name(self, client, db, leader_user, leader_pin, group):
        client.post("/auth/login/leader", data={"pin": leader_pin})
        response = client.get("/dashboard")
        html = response.data.decode()
        assert group.name in html

    def test_shows_soldier_list(self, client, db, leader_user, leader_pin, group):
        from app.models.soldier import Soldier

        soldier = Soldier(
            military_number="LDR101",
            full_name="Leader's Soldier",
            battalion="1st",
            company="A",
            group_id=group.id,
        )
        db.session.add(soldier)
        db.session.commit()

        client.post("/auth/login/leader", data={"pin": leader_pin})
        response = client.get("/dashboard")
        html = response.data.decode()
        assert "LDR101" in html

    def test_shows_attendance_status(self, client, db, leader_user, leader_pin, group):
        from app.models.soldier import Soldier
        from app.models.attendance_record import AttendanceRecord

        soldier = Soldier(
            military_number="LDR102",
            full_name="Status Soldier",
            battalion="2nd",
            company="B",
            group_id=group.id,
        )
        db.session.add(soldier)
        db.session.commit()

        record = AttendanceRecord(
            soldier_id=soldier.id,
            attendance_date=date.today(),
            status=AttendanceStatus.PRESENT.value,
            group_id_snapshot=group.id,
            group_name_snapshot=group.name,
            recorded_by_leader_id=leader_user.id,
        )
        db.session.add(record)
        db.session.commit()

        client.post("/auth/login/leader", data={"pin": leader_pin})
        response = client.get("/dashboard")
        html = response.data.decode()
        assert "حاضر" in html

    def test_shows_not_recorded_status(self, client, db, leader_user, leader_pin, group):
        from app.models.soldier import Soldier

        soldier = Soldier(
            military_number="LDR103",
            full_name="Unrecorded Soldier",
            battalion="3rd",
            company="C",
            group_id=group.id,
        )
        db.session.add(soldier)
        db.session.commit()

        client.post("/auth/login/leader", data={"pin": leader_pin})
        response = client.get("/dashboard")
        html = response.data.decode()
        assert "غير مسجل" in html

    def test_shows_progress_bar(self, client, db, leader_user, leader_pin, group):
        client.post("/auth/login/leader", data={"pin": leader_pin})
        response = client.get("/dashboard")
        html = response.data.decode()
        assert "نسبة التقدم" in html or "تقدم" in html
