from datetime import datetime

from flask import g, current_app


def inject_global_context() -> dict:
    return {
        "now": datetime.now,
        "timezone": getattr(g, "timezone", current_app.config.get("TIMEZONE", "UTC")),
        "app_name": "Attendance Management System",
    }
