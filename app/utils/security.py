from flask import current_app
from app.extensions.bcrypt import bcrypt


def hash_password(password: str) -> str:
    rounds = current_app.config.get("BCRYPT_LOG_ROUNDS", 12)
    return bcrypt.generate_password_hash(password, rounds=rounds).decode("utf-8")


def check_password(password: str, password_hash: str) -> bool:
    return bcrypt.check_password_hash(password_hash, password)


def hash_pin(pin: str) -> str:
    rounds = current_app.config.get("BCRYPT_LOG_ROUNDS", 12)
    return bcrypt.generate_password_hash(pin, rounds=rounds).decode("utf-8")


def check_pin(pin: str, pin_hash: str) -> bool:
    return bcrypt.check_password_hash(pin_hash, pin)
