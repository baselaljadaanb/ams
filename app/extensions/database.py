from __future__ import annotations

import logging
import uuid
from contextlib import contextmanager
from typing import Any, Generator

from flask import current_app
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import MetaData, event
from sqlalchemy.engine import Engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(element, compiler, **kw):
    return "JSON"

logger = logging.getLogger(__name__)

convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

metadata = MetaData(naming_convention=convention)
db = SQLAlchemy(metadata=metadata)


def init_db(app: Any) -> None:
    db.init_app(app)
    _register_sqlite_functions(app)
    _configure_engine_logging(app)


def _register_sqlite_functions(app: Any) -> None:
    @event.listens_for(Engine, "connect")
    def _register_sqlite_gen_random_uuid(dbapi_connection, connection_record):
        if hasattr(dbapi_connection, "create_function"):

            def gen_random_uuid():
                return uuid.uuid4().hex

            dbapi_connection.create_function("gen_random_uuid", 0, gen_random_uuid)


def _configure_engine_logging(app: Any) -> None:
    @event.listens_for(Engine, "handle_error")
    def listen_for_engine_error(ctx: Any) -> None:
        app.logger.error(
            "Database error: %s",
            str(ctx.original_exception),
            exc_info=ctx.is_disconnect,
        )


@contextmanager
def db_session() -> Generator[Any, None, None]:
    session = db.session
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        logger.exception("Database session rolled back due to error")
        raise
    finally:
        session.close()
