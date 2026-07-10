from config.default import DefaultConfig


class TestingConfig(DefaultConfig):
    TESTING = True
    DEBUG = True
    SECRET_KEY = "test-secret-key"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_SECURE = False
    BCRYPT_LOG_ROUNDS = 4
    WTF_CSRF_ENABLED = False
