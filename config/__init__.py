import os
from dotenv import load_dotenv

load_dotenv()


def load_config():
    env = os.getenv("FLASK_ENV", "development")
    if env == "production":
        from config.production import ProductionConfig
        return ProductionConfig()
    elif env == "testing":
        from config.testing import TestingConfig
        return TestingConfig()
    from config.development import DevelopmentConfig
    return DevelopmentConfig()
