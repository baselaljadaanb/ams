from app.extensions.database import db
from app.services.auth_service import AuthService


class TestAuthService:
    def test_authenticate_admin_success(self, admin_user, admin_email, admin_password):
        service = AuthService()
        user = service.authenticate_admin(admin_email, admin_password)
        assert user is not None
        assert user.role == "admin"
        assert user.is_admin is True
        assert user.is_leader is False

    def test_authenticate_admin_wrong_password(self, admin_user, admin_email):
        service = AuthService()
        user = service.authenticate_admin(admin_email, "wrongpassword")
        assert user is None

    def test_authenticate_admin_wrong_email(self, admin_user, admin_password):
        service = AuthService()
        user = service.authenticate_admin("nonexistent@test.local", admin_password)
        assert user is None

    def test_authenticate_admin_inactive(self, admin_user, admin_email, admin_password):
        admin_user.is_active = False
        db.session.flush()

        service = AuthService()
        user = service.authenticate_admin(admin_email, admin_password)
        assert user is None

    def test_authenticate_leader_success(self, leader_user, leader_pin):
        service = AuthService()
        user = service.authenticate_leader(leader_pin)
        assert user is not None
        assert user.role == "leader"
        assert user.is_leader is True
        assert user.is_admin is False
        assert str(user.group_id) == str(leader_user.group_id)

    def test_authenticate_leader_wrong_pin(self, leader_user):
        service = AuthService()
        user = service.authenticate_leader("9999")
        assert user is None

    def test_authenticate_leader_inactive(self, leader_user, leader_pin):
        leader_user.is_active = False
        db.session.flush()

        service = AuthService()
        user = service.authenticate_leader(leader_pin)
        assert user is None

    def test_authenticate_leader_locked(self, leader_user, leader_pin):
        from datetime import datetime, timedelta, timezone
        leader_user.locked_until = datetime.now(timezone.utc) + timedelta(hours=1)
        db.session.flush()

        service = AuthService()
        user = service.authenticate_leader(leader_pin)
        assert user is None
