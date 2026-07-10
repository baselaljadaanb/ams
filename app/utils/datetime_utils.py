from datetime import datetime, timezone, date


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def today_date_str() -> str:
    return date.today().isoformat()


def is_today(dt: date) -> bool:
    return dt == date.today()


def is_past_date(dt: date) -> bool:
    return dt < date.today()


def is_future_date(dt: date) -> bool:
    return dt > date.today()
