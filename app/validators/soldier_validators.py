from __future__ import annotations

from app.exceptions.validation_exceptions import FieldValidationError


def validate_soldier_name(name: str) -> str:
    name = name.strip()
    if not name:
        raise FieldValidationError("full_name", "Full name is required.")
    if len(name) > 200:
        raise FieldValidationError("full_name", "Full name must not exceed 200 characters.")
    return name


def validate_military_number(military_number: str) -> str:
    military_number = military_number.strip()
    if not military_number:
        raise FieldValidationError("military_number", "Military number is required.")
    if len(military_number) > 50:
        raise FieldValidationError("military_number", "Military number must not exceed 50 characters.")
    return military_number
