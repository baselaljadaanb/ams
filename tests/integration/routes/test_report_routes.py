from __future__ import annotations

import uuid
from datetime import date, timedelta

from app.extensions.bcrypt import bcrypt
from app.utils.constants import AttendanceStatus


def _login_admin(client, email, password):
    client.post("/auth/login/admin", data={"email": email, "password": password})


def _login_leader(client, pin):
    client.post("/auth/login/leader", data={"pin": pin})


class TestReportDailyAuth:
    def test_report_daily_requires_auth(self, client):
        response = client.get("/reports/daily")
        assert response.status_code in (302, 403)

    def test_report_daily_allows_admin(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/reports/daily")
        assert response.status_code == 200

    def test_report_daily_allows_leader(self, client, db, leader_user, leader_pin):
        _login_leader(client, leader_pin)
        response = client.get("/reports/daily")
        assert response.status_code == 200


class TestReportDailyContent:
    def test_report_daily_shows_summary_cards(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/reports/daily")
        html = response.data.decode()
        assert "إجمالي الجنود" in html
        assert "الحاضر" in html
        assert "مبرر" in html
        assert "غير مبرر" in html

    def test_report_daily_shows_records(self, client, db, admin_user, admin_email, admin_password, group, leader_user):
        from app.models.soldier import Soldier
        from app.models.attendance_record import AttendanceRecord

        soldier = Soldier(
            military_number="RPT101",
            full_name="Report Soldier",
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
            recorded_by_leader_id=leader_user.id,
        )
        db.session.add(record)
        db.session.commit()

        _login_admin(client, admin_email, admin_password)
        response = client.get("/reports/daily")
        html = response.data.decode()
        assert "RPT101" in html
        assert "Report Soldier" in html

    def test_report_daily_with_date_filter(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        date_str = date.today().isoformat()
        response = client.get(f"/reports/daily?date={date_str}")
        assert response.status_code == 200

    def test_report_daily_with_group_filter(self, client, db, admin_user, admin_email, admin_password, group):
        _login_admin(client, admin_email, admin_password)
        response = client.get(f"/reports/daily?group_id={group.id}")
        assert response.status_code == 200

    def test_report_daily_leader_sees_own_group(self, client, db, leader_user, leader_pin, group):
        _login_leader(client, leader_pin)
        response = client.get("/reports/daily")
        html = response.data.decode()
        assert group.name in html


class TestReportHistoricalAuth:
    def test_report_historical_requires_auth(self, client):
        response = client.get("/reports/historical")
        assert response.status_code in (302, 403)

    def test_report_historical_allows_admin(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/reports/historical")
        assert response.status_code == 200

    def test_report_historical_allows_leader(self, client, db, leader_user, leader_pin):
        _login_leader(client, leader_pin)
        response = client.get("/reports/historical")
        assert response.status_code == 200


class TestReportHistoricalContent:
    def test_report_historical_shows_table(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/reports/historical")
        html = response.data.decode()
        assert "سجلات الحضور" in html or "التقرير التاريخي" in html

    def test_report_historical_pagination(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/reports/historical?page=1")
        assert response.status_code == 200

    def test_report_historical_with_date_range(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        date_from = (date.today() - timedelta(days=7)).isoformat()
        date_to = date.today().isoformat()
        response = client.get(f"/reports/historical?date_from={date_from}&date_to={date_to}")
        assert response.status_code == 200

    def test_report_historical_with_status_filter(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/reports/historical?status=present")
        assert response.status_code == 200


class TestReportGroupsAuth:
    def test_report_groups_requires_auth(self, client):
        response = client.get("/reports/groups")
        assert response.status_code in (302, 403)

    def test_report_groups_blocks_leader(self, client, db, leader_user, leader_pin):
        _login_leader(client, leader_pin)
        response = client.get("/reports/groups")
        assert response.status_code == 403

    def test_report_groups_allows_admin(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/reports/groups")
        assert response.status_code == 200


class TestReportGroupsContent:
    def test_report_groups_shows_data(self, client, db, admin_user, admin_email, admin_password, group):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/reports/groups")
        html = response.data.decode()
        assert group.name in html

    def test_report_groups_shows_table_headers(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/reports/groups")
        html = response.data.decode()
        assert "اسم المجموعة" in html
        assert "إجمالي الجنود" in html
        assert "نسبة الحضور" in html

    def test_report_groups_with_date_range(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        date_from = (date.today() - timedelta(days=7)).isoformat()
        date_to = date.today().isoformat()
        response = client.get(f"/reports/groups?date_from={date_from}&date_to={date_to}")
        assert response.status_code == 200


class TestReportSoldiersAuth:
    def test_report_soldiers_requires_auth(self, client):
        response = client.get("/reports/soldiers")
        assert response.status_code in (302, 403)

    def test_report_soldiers_blocks_leader(self, client, db, leader_user, leader_pin):
        _login_leader(client, leader_pin)
        response = client.get("/reports/soldiers")
        assert response.status_code == 403

    def test_report_soldiers_allows_admin(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/reports/soldiers")
        assert response.status_code == 200


class TestReportSoldiersContent:
    def test_report_soldiers_shows_list(self, client, db, admin_user, admin_email, admin_password, group):
        from app.models.soldier import Soldier

        soldier = Soldier(
            military_number="SOL101",
            full_name="Soldier Report",
            battalion="1st",
            company="A",
            group_id=group.id,
        )
        db.session.add(soldier)
        db.session.commit()

        _login_admin(client, admin_email, admin_password)
        response = client.get("/reports/soldiers")
        html = response.data.decode()
        assert "SOL101" in html
        assert "Soldier Report" in html

    def test_report_soldiers_shows_table_headers(self, client, db, admin_user, admin_email, admin_password):
        _login_admin(client, admin_email, admin_password)
        response = client.get("/reports/soldiers")
        html = response.data.decode()
        assert "الرقم العسكري" in html
        assert "الاسم الكامل" in html
        assert "إجمالي الحضور" in html
        assert "إجمالي الغياب" in html
        assert "نسبة الحضور" in html

    def test_report_soldiers_with_group_filter(self, client, db, admin_user, admin_email, admin_password, group):
        _login_admin(client, admin_email, admin_password)
        response = client.get(f"/reports/soldiers?group_id={group.id}")
        assert response.status_code == 200

    def test_report_soldiers_with_search(self, client, db, admin_user, admin_email, admin_password, group):
        from app.models.soldier import Soldier

        soldier = Soldier(
            military_number="SRCH101",
            full_name="Searchable Soldier",
            battalion="1st",
            company="A",
            group_id=group.id,
        )
        db.session.add(soldier)
        db.session.commit()

        _login_admin(client, admin_email, admin_password)
        response = client.get("/reports/soldiers?search=Searchable")
        html = response.data.decode()
        assert "Searchable Soldier" in html
