from __future__ import annotations

from functools import wraps

from flask import request, current_app, render_template


def rate_limit(max_attempts: int | None = None, window_minutes: int | None = None):
    def decorator(f):
        @wraps(f)
        def decorated_view(*args, **kwargs):
            from app.extensions.database import db
            from app.repositories.login_attempt_repository import LoginAttemptRepository

            max_attempts_val = max_attempts or current_app.config.get("LOGIN_MAX_ATTEMPTS", 5)
            window = window_minutes or current_app.config.get("LOGIN_LOCKOUT_MINUTES", 15)

            identifier = (
                request.form.get("email")
                or request.form.get("pin")
                or request.remote_addr
                or "unknown"
            )

            if request.endpoint == "auth.leader_login_post":
                identifier = f"pin:{identifier}"

            repo = LoginAttemptRepository(db.session)
            recent_failures = repo.get_recent_failures(identifier, window)

            if recent_failures >= max_attempts_val:
                current_app.logger.warning(
                    "Rate limit triggered for '%s': %d failures in %d min",
                    identifier,
                    recent_failures,
                    window,
                )
                return render_template("errors/429.html"), 429

            return f(*args, **kwargs)

        return decorated_view

    return decorator
