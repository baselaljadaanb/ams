import uuid

import pytest

from app import create_app
from app.extensions import db as _db
from app.extensions.bcrypt import bcrypt


@pytest.fixture(scope="session")
def app():
    app = create_app("testing")
    with app.app_context():
        _db.create_all()
        yield app
        _db.drop_all()


@pytest.fixture(scope="function")
def db(app):
    yield _db
    _db.session.rollback()
    _db.drop_all()
    _db.create_all()


@pytest.fixture(scope="function")
def client(app):
    return app.test_client()


@pytest.fixture(scope="function")
def session(db):
    return db.session


@pytest.fixture
def admin_password() -> str:
    return "admin123"


@pytest.fixture
def admin_email() -> str:
    return "admin@test.local"


@pytest.fixture
def admin_user(db, admin_email, admin_password) -> object:
    from app.models.administrator import Administrator

    pw_hash = bcrypt.generate_password_hash(admin_password).decode("utf-8")
    admin = Administrator(
        email=admin_email,
        password_hash=pw_hash,
        full_name="Test Admin",
        is_active=True,
    )
    db.session.add(admin)
    db.session.flush()
    return admin


@pytest.fixture
def group(db):
    from app.models.group import Group

    g = Group(name="Test Group", description="Test group description")
    db.session.add(g)
    db.session.flush()
    return g


@pytest.fixture
def leader_pin() -> str:
    return "1234"


@pytest.fixture
def leader_user(db, group, leader_pin):
    import hashlib
    from app.models.leader import Leader

    pin_hash = bcrypt.generate_password_hash(leader_pin).decode("utf-8")
    pin_hash_lookup = hashlib.sha256(leader_pin.encode()).hexdigest()
    leader = Leader(
        full_name="Test Leader",
        pin_hash=pin_hash,
        pin_hash_lookup=pin_hash_lookup,
        group_id=group.id,
        is_active=True,
    )
    db.session.add(leader)
    db.session.flush()
    return leader
