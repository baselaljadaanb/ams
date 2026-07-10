from flask import session, g, current_app


def set_timezone() -> None:
    tz = current_app.config.get("TIMEZONE", "UTC")
    g.timezone = tz
