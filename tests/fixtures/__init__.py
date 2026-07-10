import pytest

from app.extensions.database import db
from app.models.administrator import Administrator
from app.models.group import Group
from app.models.leader import Leader
from app.extensions.bcrypt import bcrypt


@pytest.fixture
def admin_password() -> str:
    return "admin123"


@pytest.fixture
def admin_email() -> str:
    return "admin@test.local"


@pytest.fixture
def admin_user(admin_email, admin_password) -> Administrator:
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
def group() -> Group:
    g = Group(name="Test Group", description="Test group description")
    db.session.add(g)
    db.session.flush()
    return g


@pytest.fixture
def leader_pin() -> str:
    return "1234"


@pytest.fixture
def leader_user(group, leader_pin) -> Leader:
    pin_hash = bcrypt.generate_password_hash(leader_pin).decode("utf-8")
    leader = Leader(
        full_name="Test Leader",
        pin_hash=pin_hash,
        group_id=group.id,
        is_active=True,
    )
    db.session.add(leader)
    db.session.flush()
    return leader
