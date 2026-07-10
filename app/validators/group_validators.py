from __future__ import annotations

from app.exceptions.validation_exceptions import FieldValidationError


def validate_group_name(name: str) -> str:
    name = name.strip()
    if not name:
        raise FieldValidationError("name", "Group name is required.")
    if len(name) < 2:
        raise FieldValidationError("name", "Group name must be at least 2 characters.")
    if len(name) > 100:
        raise FieldValidationError("name", "Group name must not exceed 100 characters.")
    return name
