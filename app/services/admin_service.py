from __future__ import annotations

import uuid

from app.extensions.bcrypt import bcrypt
from app.extensions.database import db
from app.models.administrator import Administrator
from app.repositories.admin_repository import AdminRepository
from app.repositories.audit_repository import AuditRepository
from app.utils.constants import AuditAction, AuditEntity


class AdminService:
    def __init__(self) -> None:
        self.repo = AdminRepository(db.session)

    def get_by_id(self, admin_id: uuid.UUID) -> Administrator | None:
        return self.repo.get_by_id(admin_id)

    def get_by_email(self, email: str) -> Administrator | None:
        return self.repo.get_by_email(email)

    def update_profile(self, admin_id: uuid.UUID, full_name: str) -> Administrator | None:
        return self.repo.update(admin_id, full_name=full_name)

    def change_password(self, admin_id: uuid.UUID, current_password: str, new_password: str) -> bool:
        admin = self.repo.get_by_id(admin_id)
        if not admin or not bcrypt.check_password_hash(admin.password_hash, current_password):
            return False
        new_hash = bcrypt.generate_password_hash(new_password).decode("utf-8")
        self.repo.update(admin_id, password_hash=new_hash)
        return True

    def create_admin(self, email: str, password: str, full_name: str) -> Administrator:
        from app.extensions.bcrypt import bcrypt
        password_hash = bcrypt.generate_password_hash(password).decode("utf-8")
        admin = self.repo.create_admin(
            email=email,
            password_hash=password_hash,
            full_name=full_name,
        )
        AuditRepository(db.session).log(
            action_type=AuditAction.CREATED.value,
            entity_type=AuditEntity.ADMINISTRATOR.value,
            entity_id=admin.id,
            details={"email": email, "full_name": full_name},
        )
        return admin
