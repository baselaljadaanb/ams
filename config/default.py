from datetime import timedelta
import os


class DefaultConfig:
    SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")
    SESSION_COOKIE_SECURE = False
    SESSION_COOKIE_NAME = "ams_session"
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "postgresql://localhost:5432/attendance_management_system")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {}

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)

    TIMEZONE = os.getenv("TIMEZONE", "UTC")

    BCRYPT_LOG_ROUNDS = 12

    LOGIN_MAX_ATTEMPTS = 5
    LOGIN_LOCKOUT_MINUTES = 15
    LEADER_PIN_LOCKOUT_MINUTES = 15

    DEFAULT_PAGE_SIZE = 25

    MAX_CONTENT_LENGTH = 1 * 1024 * 1024
