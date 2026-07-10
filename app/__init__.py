import os
import logging
from flask import Flask

from config import load_config
from app.extensions import db, init_db, login_manager, migrate, bcrypt, csrf
from app.logging.app_logger import configure_app_logging
from app.logging.error_logger import configure_error_logging


def create_app(config_name: str | None = None) -> Flask:
    app = Flask(__name__)

    if config_name:
        from config.default import DefaultConfig
        from config.development import DevelopmentConfig
        from config.production import ProductionConfig
        from config.testing import TestingConfig

        config_map = {
            "default": DefaultConfig,
            "development": DevelopmentConfig,
            "production": ProductionConfig,
            "testing": TestingConfig,
        }
        cls = config_map.get(config_name, DefaultConfig)
        app.config.from_object(cls)
        if cls.SECRET_KEY in (None, "change-me-in-production"):
            raise RuntimeError("SECRET_KEY environment variable is required")
    else:
        cfg_obj = load_config()
        app.config.from_object(cfg_obj)
        if app.config["SECRET_KEY"] in (None, "change-me-in-production"):
            raise RuntimeError("SECRET_KEY environment variable is required")

    initialize_extensions(app)
    configure_logging(app)
    register_blueprints(app)
    register_error_handlers(app)
    register_context_processors(app)
    register_before_request(app)
    register_commands(app)

    return app


def initialize_extensions(app: Flask) -> None:
    init_db(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    bcrypt.init_app(app)
    csrf.init_app(app)


def configure_logging(app: Flask) -> None:
    log_level = os.getenv("LOG_LEVEL", "DEBUG" if app.debug else "INFO")
    configure_app_logging(app, log_level)
    configure_error_logging(app, log_level)


def register_blueprints(app: Flask) -> None:
    from app.routes.auth_routes import auth_bp
    from app.routes.dashboard_routes import dashboard_bp
    from app.routes.group_routes import group_bp
    from app.routes.leader_routes import leader_bp
    from app.routes.soldier_routes import soldier_bp
    from app.routes.attendance_routes import attendance_bp
    from app.routes.audit_routes import audit_bp
    from app.routes.profile_routes import profile_bp
    from app.routes.statistics_routes import statistics_bp
    from app.routes.report_routes import reports_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(group_bp)
    app.register_blueprint(leader_bp)
    app.register_blueprint(soldier_bp)
    app.register_blueprint(attendance_bp)
    app.register_blueprint(audit_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(statistics_bp)
    app.register_blueprint(reports_bp)


def register_error_handlers(app: Flask) -> None:
    from app.middlewares.csrf_middleware import init_csrf_error_handler
    init_csrf_error_handler(app)

    from app.middlewares.error_handlers import (
        handle_400,
        handle_401,
        handle_403,
        handle_404,
        handle_429,
        handle_500,
        handle_validation_exception,
        handle_business_exception,
        handle_not_found_exception,
        handle_auth_exception,
    )

    app.register_error_handler(400, handle_400)
    app.register_error_handler(401, handle_401)
    app.register_error_handler(403, handle_403)
    app.register_error_handler(404, handle_404)
    app.register_error_handler(429, handle_429)
    app.register_error_handler(500, handle_500)

    from app.exceptions.validation_exceptions import ValidationException
    from app.exceptions.business_exceptions import BusinessException
    from app.exceptions.not_found_exceptions import NotFoundException
    from app.exceptions.auth_exceptions import AuthenticationException

    app.register_error_handler(ValidationException, handle_validation_exception)
    app.register_error_handler(BusinessException, handle_business_exception)
    app.register_error_handler(NotFoundException, handle_not_found_exception)
    app.register_error_handler(AuthenticationException, handle_auth_exception)


def register_context_processors(app: Flask) -> None:
    from app.utils.template_helpers import inject_global_context

    app.context_processor(inject_global_context)


def register_before_request(app: Flask) -> None:
    from app.middlewares.session_middleware import load_session
    from app.middlewares.timezone_middleware import set_timezone
    from app.middlewares.security_headers_middleware import inject_security_headers

    app.before_request(load_session)
    app.before_request(set_timezone)
    app.after_request(inject_security_headers)


def register_commands(app: Flask) -> None:
    from scripts.seed_admin import seed_admin_command

    app.cli.add_command(seed_admin_command)


app = create_app()
