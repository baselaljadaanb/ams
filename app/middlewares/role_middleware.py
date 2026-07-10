from __future__ import annotations

import uuid
from functools import wraps

from flask import g, abort, flash, redirect, url_for
from flask_login import current_user


def admin_required(f):
    @wraps(f)
    def decorated_view(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.admin_login"))
        if not getattr(current_user, "is_admin", False):
            abort(403)
        return f(*args, **kwargs)

    return decorated_view


def leader_required(f):
    @wraps(f)
    def decorated_view(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.leader_login"))
        if not getattr(current_user, "is_leader", False):
            abort(403)
        return f(*args, **kwargs)

    return decorated_view


def login_required_any(f):
    @wraps(f)
    def decorated_view(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.admin_login"))
        return f(*args, **kwargs)

    return decorated_view


def group_access_required(f):
    @wraps(f)
    def decorated_view(*args, **kwargs):
        if not current_user.is_authenticated or not getattr(current_user, "is_leader", False):
            abort(403)

        leader_group_id: uuid.UUID | None = getattr(current_user, "group_id", None)
        route_group_id = kwargs.get("group_id")

        if route_group_id and leader_group_id:
            try:
                if str(leader_group_id) != str(route_group_id):
                    abort(403)
            except (ValueError, TypeError):
                abort(403)

        return f(*args, **kwargs)

    return decorated_view
