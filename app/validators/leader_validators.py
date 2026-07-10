from __future__ import annotations

from app.exceptions.validation_exceptions import FieldValidationError


def validate_leader_name(name: str) -> str:
    name = name.strip()
    if not name:
        raise FieldValidationError("full_name", "Full name is required.")
    if len(name) > 200:
        raise FieldValidationError("full_name", "Full name must not exceed 200 characters.")
    return name


def validate_pin(pin: str) -> str:
    if not pin or len(pin) != 4 or not pin.isdigit():
        raise FieldValidationError("pin", "PIN must be exactly 4 digits.")
    return pin
