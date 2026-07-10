from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone

from flask import current_app

from app.extensions.bcrypt import bcrypt
from app.extensions.database import db
from app.extensions.login_manager import make_admin_user, make_leader_user
from app.models.administrator import Administrator
from app.models.leader import Leader
from app.repositories.admin_repository import AdminRepository
from app.repositories.leader_repository import LeaderRepository
from app.repositories.login_attempt_repository import LoginAttemptRepository


class AuthService:
    def __init__(self) -> None:
        self.admin_repo = AdminRepository(db.session)
        self.leader_repo = LeaderRepository(db.session)
        self.login_attempt_repo = LoginAttemptRepository(db.session)

    def authenticate_admin(self, email: str, password: str, ip_address: str | None = None):
        if self._is_admin_rate_limited(email):
            return None

        admin = self.admin_repo.get_by_email(email)
        if not admin:
            self.login_attempt_repo.log_attempt(
                identifier=email,
                attempt_type="admin",
                success=False,
                ip_address=ip_address,
            )
            return None

        if not bcrypt.check_password_hash(admin.password_hash, password):
            self.login_attempt_repo.log_attempt(
                identifier=email,
                attempt_type="admin",
                success=False,
                ip_address=ip_address,
            )
            return None

        self.admin_repo.update_last_login(admin.id)
        self.login_attempt_repo.log_attempt(
            identifier=email,
            attempt_type="admin",
            success=True,
            ip_address=ip_address,
        )
        return make_admin_user(admin)

    def is_admin_rate_limited(self, email: str) -> bool:
        return self._is_admin_rate_limited(email)

    def _is_admin_rate_limited(self, email: str) -> bool:
        max_attempts = current_app.config.get("LOGIN_MAX_ATTEMPTS", 5)
        window = current_app.config.get("LOGIN_LOCKOUT_MINUTES", 15)
        recent = self.login_attempt_repo.get_recent_failures(email, window)
        return recent >= max_attempts

    def authenticate_leader(self, pin: str, ip_address: str | None = None):
        pin_hash_lookup = hashlib.sha256(pin.encode()).hexdigest()
        matched_leader = db.session.query(Leader).filter(
            Leader.is_active.is_(True),
            Leader.pin_hash_lookup == pin_hash_lookup,
        ).first()

        if not matched_leader:
            self.login_attempt_repo.log_attempt(
                identifier="pin_unknown",
                attempt_type="leader",
                success=False,
                ip_address=ip_address,
            )
            return None

        identifier = str(matched_leader.id)

        if matched_leader.locked_until and matched_leader.locked_until > datetime.now(timezone.utc):
            self.login_attempt_repo.log_attempt(
                identifier=identifier,
                attempt_type="leader",
                success=False,
                ip_address=ip_address,
            )
            current_app.logger.warning(
                "Locked leader %s attempted login while locked until %s",
                matched_leader.id, matched_leader.locked_until,
            )
            return None

        if self._is_leader_rate_limited(matched_leader):
            return None

        if not bcrypt.check_password_hash(matched_leader.pin_hash, pin):
            self.login_attempt_repo.log_attempt(
                identifier=identifier,
                attempt_type="leader",
                success=False,
                ip_address=ip_address,
            )
            return None

        self.leader_repo.update_last_login(matched_leader.id)
        self.login_attempt_repo.log_attempt(
            identifier=identifier,
            attempt_type="leader",
            success=True,
            ip_address=ip_address,
        )
        return make_leader_user(matched_leader)

    def _is_leader_rate_limited(self, leader: Leader) -> bool:
        max_attempts = current_app.config.get("LOGIN_MAX_ATTEMPTS", 5)
        window = current_app.config.get("LOGIN_LOCKOUT_MINUTES", 15)

        identifier = str(leader.id)
        recent = self.login_attempt_repo.get_recent_failures(identifier, window)

        if recent >= max_attempts:
            from datetime import timedelta
            lock_duration = current_app.config.get("LEADER_PIN_LOCKOUT_MINUTES", 15)
            self.leader_repo.record_failed_attempt(leader.id)
            current_app.logger.warning(
                "Leader %s rate limited: %d failures in %d minutes",
                leader.id, recent, window,
            )
            return True

        return False

    @staticmethod
    def get_leader_by_pin_hash(pin: str) -> Leader | None:
        pin_hash_lookup = hashlib.sha256(pin.encode()).hexdigest()
        return db.session.query(Leader).filter(
            Leader.is_active.is_(True),
            Leader.pin_hash_lookup == pin_hash_lookup,
        ).first()
