from config.default import DefaultConfig


class DevelopmentConfig(DefaultConfig):
    DEBUG = True
    SESSION_COOKIE_SECURE = False
    BCRYPT_LOG_ROUNDS = 4
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_size": 5,
        "pool_recycle": 300,
        "pool_pre_ping": True,
    }
