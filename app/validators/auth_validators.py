from __future__ import annotations

from app.exceptions.validation_exceptions import FieldValidationError


def validate_leader_login(pin: str) -> str:
    if not pin or not pin.strip():
        raise FieldValidationError("pin", "PIN is required.")
    if len(pin) != 4 or not pin.isdigit():
        raise FieldValidationError("pin", "PIN must be exactly 4 digits.")
    return pin


def validate_leader_pin_change(
    current_pin: str,
    new_pin: str,
    confirm_pin: str,
) -> None:
    if not current_pin:
        raise FieldValidationError("current_pin", "Current PIN is required.")
    if not new_pin or len(new_pin) != 4 or not new_pin.isdigit():
        raise FieldValidationError("new_pin", "New PIN must be exactly 4 digits.")
    if new_pin != confirm_pin:
        raise FieldValidationError("confirm_pin", "PINs do not match.")
    if current_pin == new_pin:
        raise FieldValidationError("new_pin", "New PIN must be different from current PIN.")
