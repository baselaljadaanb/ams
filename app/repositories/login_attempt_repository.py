from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import func

from app.models.login_attempt import LoginAttempt
from app.repositories.base_repository import BaseRepository


class LoginAttemptRepository(BaseRepository[LoginAttempt]):
    def __init__(self, session):
        super().__init__(session, LoginAttempt)

    def log_attempt(
        self,
        identifier: str,
        attempt_type: str,
        success: bool,
        ip_address: str | None = None,
    ) -> LoginAttempt:
        return self.create(
            identifier=identifier,
            attempt_type=attempt_type,
            success=success,
            ip_address=ip_address,
        )

    def get_recent_failures(
        self,
        identifier: str,
        minutes: int = 15,
    ) -> int:
        since = datetime.now(timezone.utc) - timedelta(minutes=minutes)
        return self.session.query(func.count(LoginAttempt.id)).filter(
            LoginAttempt.identifier == identifier,
            LoginAttempt.success.is_(False),
            LoginAttempt.created_at >= since,
        ).scalar() or 0

    def get_recent_attempts_from_ip(
        self,
        ip_address: str,
        minutes: int = 15,
    ) -> int:
        since = datetime.now(timezone.utc) - timedelta(minutes=minutes)
        return self.session.query(func.count(LoginAttempt.id)).filter(
            LoginAttempt.ip_address == ip_address,
            LoginAttempt.created_at >= since,
        ).scalar() or 0

    def get_last_success(
        self,
        identifier: str,
        attempt_type: str,
    ) -> LoginAttempt | None:
        return self.session.query(LoginAttempt).filter(
            LoginAttempt.identifier == identifier,
            LoginAttempt.attempt_type == attempt_type,
            LoginAttempt.success.is_(True),
        ).order_by(LoginAttempt.created_at.desc()).first()
