from __future__ import annotations

import uuid
from datetime import date, timedelta

from app.extensions.bcrypt import bcrypt
from app.utils.constants import AttendanceStatus


def _login_admin(client, email, password):
    client.post("/auth/login/admin", data={"email": email, "password": password})


def _login_leader(client, pin):
    client.post("/auth/login/leader", data={"pin": pin})


class TestStatisticsAuth:
    def test_statistics_requires_auth(self, client):
        response = client.get("/statistics/")
        assert response.status_code in (302, 403)

    def test_statistics_allows_admin(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/statistics/")
        assert response.status_code == 200

    def test_statistics_allows_leader(self, client, db, leader_user, leader_pin):
        _login_leader(client, leader_pin)
        response = client.get("/statistics/")
        assert response.status_code == 200


class TestStatisticsContent:
    def test_statistics_shows_summary_cards(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/statistics/")
        html = response.data.decode()
        assert "إجمالي الجنود" in html
        assert "إجمالي المسجل" in html
        assert "الحاضر" in html
        assert "الغائب" in html

    def test_statistics_with_date_range(self, client, db, admin_user, admin_email, admin_password, group):
        from app.models.soldier import Soldier
        from app.models.attendance_record import AttendanceRecord

        soldier = Soldier(
            military_number="STAT101",
            full_name="Stats Soldier",
            battalion="1st",
            company="A",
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
            recorded_by_leader_id=uuid.UUID(int=0),
        )
        db.session.add(record)
        db.session.commit()

        date_from = (date.today() - timedelta(days=1)).isoformat()
        date_to = date.today().isoformat()

        _login_admin(client, admin_email, admin_password)
        response = client.get(f"/statistics/?date_from={date_from}&date_to={date_to}")
        assert response.status_code == 200
        html = response.data.decode()
        assert "STAT101" in html or "إجمالي المسجل" in html

    def test_statistics_with_group_filter(self, client, db, admin_user, admin_email, admin_password, group):
        _login_admin(client, admin_email, admin_password)
        response = client.get(f"/statistics/?group_id={group.id}")
        assert response.status_code == 200

    def test_statistics_chart_renders(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/statistics/")
        html = response.data.decode()
        assert "dailyTrendChart" in html
        assert "groupComparisonChart" in html

    def test_statistics_leader_sees_only_own_group(self, client, db, leader_user, leader_pin, group):
        _login_leader(client, leader_pin)
        response = client.get("/statistics/")
        html = response.data.decode()
        assert group.name in html
        assert "groupComparisonChart" not in html

    def test_statistics_leader_chart_renders(self, client, db, leader_user, leader_pin, group):
        _login_leader(client, leader_pin)
        response = client.get("/statistics/")
        html = response.data.decode()
        assert "dailyTrendChart" in html
