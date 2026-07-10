from __future__ import annotations

import uuid

from app.models.administrator import Administrator
from app.repositories.base_repository import BaseRepository


class AdminRepository(BaseRepository[Administrator]):
    def __init__(self, session):
        super().__init__(session, Administrator)

    def get_by_email(self, email: str) -> Administrator | None:
        return self.session.query(Administrator).filter(
            Administrator.email == email,
            Administrator.is_active.is_(True),
        ).first()

    def create_admin(
        self,
        email: str,
        password_hash: str,
        full_name: str,
    ) -> Administrator:
        return self.create(
            email=email,
            password_hash=password_hash,
            full_name=full_name,
        )

    def update_last_login(self, admin_id: uuid.UUID) -> None:
        from sqlalchemy import func
        self.session.query(Administrator).filter(
            Administrator.id == admin_id,
        ).update({Administrator.last_login_at: func.now()})
        self.session.flush()
