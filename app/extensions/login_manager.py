from __future__ import annotations

import uuid

from flask_login import LoginManager, UserMixin

from app.extensions.database import db

login_manager = LoginManager()
login_manager.login_view = "auth.admin_login"
login_manager.login_message_category = "info"
login_manager.session_protection = "strong"

USER_PREFIX_ADMIN = "admin_"
USER_PREFIX_LEADER = "leader_"


class LoginUser(UserMixin):
    def __init__(
        self,
        user_id: str,
        role: str,
        full_name: str,
        group_id: uuid.UUID | None = None,
    ) -> None:
        self.id = user_id
        self.role = role
        self.full_name = full_name
        self.group_id = group_id

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def is_leader(self) -> bool:
        return self.role == "leader"

    def get_id(self) -> str:
        return self.id


def make_admin_user(admin) -> LoginUser:
    return LoginUser(
        user_id=f"{USER_PREFIX_ADMIN}{admin.id}",
        role="admin",
        full_name=admin.full_name,
    )


def make_leader_user(leader) -> LoginUser:
    return LoginUser(
        user_id=f"{USER_PREFIX_LEADER}{leader.id}",
        role="leader",
        full_name=leader.full_name,
        group_id=leader.group_id,
    )


@login_manager.user_loader
def load_user(user_id: str) -> LoginUser | None:
    import uuid
    if user_id.startswith(USER_PREFIX_ADMIN):
        raw_id = user_id[len(USER_PREFIX_ADMIN):]
        from app.models.administrator import Administrator
        admin = db.session.get(Administrator, uuid.UUID(raw_id))
        if admin and admin.is_active:
            return make_admin_user(admin)
    elif user_id.startswith(USER_PREFIX_LEADER):
        raw_id = user_id[len(USER_PREFIX_LEADER):]
        from app.models.leader import Leader
        leader = db.session.get(Leader, uuid.UUID(raw_id))
        if leader and leader.is_active:
            return make_leader_user(leader)
    return None
