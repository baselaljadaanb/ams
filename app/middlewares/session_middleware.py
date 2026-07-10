from __future__ import annotations

from flask import session, g
from flask_login import current_user


def load_session() -> None:
    # Clear stale _login_user cache from g (g is per-app-context, persists across
    # requests in testing when app_context is shared)
    if "_login_user" in g:
        del g._login_user

    if current_user.is_authenticated:
        g.role = current_user.role
        g.full_name = current_user.full_name
        g.group_id = current_user.group_id
    else:
        g.role = session.get("role", "guest")
        g.full_name = session.get("full_name", "Guest")
        g.group_id = session.get("group_id")

    session.setdefault("role", g.role)
    session.setdefault("full_name", g.full_name)
