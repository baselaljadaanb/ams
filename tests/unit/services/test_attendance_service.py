import uuid
from datetime import date, timedelta

import pytest

from app.exceptions.business_exceptions import PastDateImmutableError, FutureDateNotAllowedError
from app.exceptions.not_found_exceptions import EntityNotFoundError
from app.exceptions.validation_exceptions import FieldValidationError
from app.services.attendance_service import AttendanceService


class TestAttendanceService:
    def test_record_attendance_success(self, db, group, leader_user):
        from app.models.soldier import Soldier
        s = Soldier(military_number="111", full_name="Test Soldier", battalion="1st BN", company="A Co", group_id=group.id)
        db.session.add(s)
        db.session.flush()

        service = AttendanceService()
        result = service.record_attendance(
            soldier_id=s.id,
            status="present",
            date_recorded=date.today(),
            recorded_by=leader_user.id,
            recorded_by_role="leader",
        )
        assert result["status"] == "present"
        assert result["soldier_id"] == s.id

    def test_record_attendance_future_date(self, db, group, leader_user):
        from app.models.soldier import Soldier
        s = Soldier(military_number="111", full_name="Test", battalion="1st BN", company="A Co", group_id=group.id)
        db.session.add(s)
        db.session.flush()

        service = AttendanceService()
        with pytest.raises(FutureDateNotAllowedError):
            service.record_attendance(
                soldier_id=s.id,
                status="present",
                date_recorded=date.today() + timedelta(days=1),
                recorded_by=leader_user.id,
                recorded_by_role="leader",
            )

    def test_record_attendance_past_date(self, db, group, leader_user):
        from app.models.soldier import Soldier
        s = Soldier(military_number="111", full_name="Test", battalion="1st BN", company="A Co", group_id=group.id)
        db.session.add(s)
        db.session.flush()

        service = AttendanceService()
        with pytest.raises(PastDateImmutableError):
            service.record_attendance(
                soldier_id=s.id,
                status="present",
                date_recorded=date.today() - timedelta(days=1),
                recorded_by=leader_user.id,
                recorded_by_role="leader",
            )

    def test_record_attendance_soldier_not_found(self, db):
        service = AttendanceService()
        with pytest.raises(EntityNotFoundError):
            service.record_attendance(
                soldier_id=uuid.uuid4(),
                status="present",
                date_recorded=date.today(),
                recorded_by=uuid.uuid4(),
                recorded_by_role="leader",
            )

    def test_upsert_same_soldier_same_day(self, db, group, leader_user):
        from app.models.soldier import Soldier
        s = Soldier(military_number="111", full_name="Test", battalion="1st BN", company="A Co", group_id=group.id)
        db.session.add(s)
        db.session.flush()

        service = AttendanceService()
        r1 = service.record_attendance(
            soldier_id=s.id, status="present",
            date_recorded=date.today(), recorded_by=leader_user.id, recorded_by_role="leader",
        )
        r2 = service.record_attendance(
            soldier_id=s.id, status="absent_unjustified",
            date_recorded=date.today(), recorded_by=leader_user.id, recorded_by_role="leader",
        )
        assert r2["status"] == "absent_unjustified"

    def test_update_attendance_same_day(self, db, group, leader_user):
        from app.models.soldier import Soldier
        from app.models.attendance_record import AttendanceRecord
        s = Soldier(military_number="111", full_name="Test", battalion="1st BN", company="A Co", group_id=group.id)
        db.session.add(s)
        db.session.flush()
        record = AttendanceRecord(
            soldier_id=s.id, attendance_date=date.today(), status="present",
            group_id_snapshot=group.id, group_name_snapshot=group.name,
            recorded_by_leader_id=leader_user.id,
        )
        db.session.add(record)
        db.session.flush()

        service = AttendanceService()
        updated = service.update_attendance(record.id, status="absent_justified", justification="Medical appointment")
        assert updated["status"] == "absent_justified"

    def test_update_past_attendance_raises(self, db, group, leader_user):
        from app.models.soldier import Soldier
        from app.models.attendance_record import AttendanceRecord
        s = Soldier(military_number="111", full_name="Test", battalion="1st BN", company="A Co", group_id=group.id)
        db.session.add(s)
        db.session.flush()
        past = date.today() - timedelta(days=2)
        record = AttendanceRecord(
            soldier_id=s.id, attendance_date=past, status="present",
            group_id_snapshot=group.id, group_name_snapshot=group.name,
            recorded_by_leader_id=leader_user.id,
        )
        db.session.add(record)
        db.session.flush()

        service = AttendanceService()
        with pytest.raises(PastDateImmutableError):
            service.update_attendance(record.id, status="absent_unjustified")

    def test_bulk_record(self, db, group, leader_user):
        from app.models.soldier import Soldier
        s1 = Soldier(military_number="111", full_name="One", battalion="1st BN", company="A Co", group_id=group.id)
        s2 = Soldier(military_number="222", full_name="Two", battalion="1st BN", company="A Co", group_id=group.id)
        db.session.add_all([s1, s2])
        db.session.flush()

        service = AttendanceService()
        results = service.record_bulk_attendance(
            records=[
                {"soldier_id": s1.id, "status": "present"},
                {"soldier_id": s2.id, "status": "absent_justified", "justification": "Medical appointment"},
            ],
            date_recorded=date.today(),
            recorded_by=leader_user.id,
            recorded_by_role="leader",
        )
        assert len(results) == 2
        assert results[0]["status"] == "present"

    def test_list_by_group(self, db, group, leader_user):
        from app.models.soldier import Soldier
        from app.models.attendance_record import AttendanceRecord
        s = Soldier(military_number="111", full_name="Test", battalion="1st BN", company="A Co", group_id=group.id)
        db.session.add(s)
        db.session.flush()
        db.session.add(AttendanceRecord(
            soldier_id=s.id, attendance_date=date.today(), status="present",
            group_id_snapshot=group.id, group_name_snapshot=group.name,
            recorded_by_leader_id=leader_user.id,
        ))
        db.session.flush()

        service = AttendanceService()
        records = service.list_by_group(group.id)
        assert len(records) == 1
        assert records[0]["status"] == "present"

    def test_daily_summary(self, db, group, leader_user):
        from app.models.soldier import Soldier
        from app.models.attendance_record import AttendanceRecord
        s1 = Soldier(military_number="111", full_name="One", battalion="1st BN", company="A Co", group_id=group.id)
        s2 = Soldier(military_number="222", full_name="Two", battalion="1st BN", company="B Co", group_id=group.id)
        db.session.add_all([s1, s2])
        db.session.flush()
        db.session.add_all([
            AttendanceRecord(soldier_id=s1.id, attendance_date=date.today(), status="present",
                             group_id_snapshot=group.id, group_name_snapshot=group.name,
                             recorded_by_leader_id=leader_user.id),
            AttendanceRecord(soldier_id=s2.id, attendance_date=date.today(), status="absent_unjustified",
                             group_id_snapshot=group.id, group_name_snapshot=group.name,
                             recorded_by_leader_id=leader_user.id),
        ])
        db.session.flush()

        service = AttendanceService()
        summary = service.get_daily_summary()
        assert summary["present"] == 1
        assert summary["absent_unjustified"] == 1
        assert summary["total"] == 2

    def test_list_group_soldiers_with_status(self, db, group):
        from app.models.soldier import Soldier
        s = Soldier(military_number="111", full_name="Test", battalion="1st BN", company="A Co", group_id=group.id)
        db.session.add(s)
        db.session.flush()

        service = AttendanceService()
        result = service.list_group_soldiers_with_status(group.id)
        assert len(result) == 1
        assert result[0]["soldier_name"] == "Test"
        assert result[0]["status"] is None

    def test_get_history(self, db, group, leader_user):
        from app.models.soldier import Soldier
        from app.models.attendance_record import AttendanceRecord
        s = Soldier(military_number="111", full_name="Test", battalion="1st BN", company="A Co", group_id=group.id)
        db.session.add(s)
        db.session.flush()
        for i in range(5):
            d = date.today() - timedelta(days=i)
            db.session.add(AttendanceRecord(
                soldier_id=s.id, attendance_date=d, status="present",
                group_id_snapshot=group.id, group_name_snapshot=group.name,
                recorded_by_leader_id=leader_user.id,
            ))
        db.session.flush()

        service = AttendanceService()
        result = service.get_history(page=1, per_page=3)
        assert len(result["records"]) == 3
        assert result["total"] == 5
        assert result["pages"] == 2

    def test_get_statistics(self, db, group, leader_user):
        from app.models.soldier import Soldier
        from app.models.attendance_record import AttendanceRecord
        s = Soldier(military_number="111", full_name="Test", battalion="1st BN", company="A Co", group_id=group.id)
        db.session.add(s)
        db.session.flush()
        db.session.add(AttendanceRecord(
            soldier_id=s.id, attendance_date=date.today(), status="present",
            group_id_snapshot=group.id, group_name_snapshot=group.name,
            recorded_by_leader_id=leader_user.id,
        ))
        db.session.flush()

        service = AttendanceService()
        stats = service.get_statistics(date_from=date.today() - timedelta(days=30), date_to=date.today())
        assert stats["present"] >= 1
