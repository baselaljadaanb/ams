from __future__ import annotations

from app.exceptions.validation_exceptions import FieldValidationError
from app.utils.constants import AttendanceStatus, ATTENDANCE_STATUSES


def validate_attendance_status(status: str, justification: str | None = None) -> str:
    if status not in ATTENDANCE_STATUSES:
        raise FieldValidationError(
            "status",
            f"Invalid status. Must be one of: {', '.join(ATTENDANCE_STATUSES)}.",
        )
    if status == AttendanceStatus.PRESENT.value and justification:
        raise FieldValidationError("justification", "Justification is not allowed when status is 'present'.")
    if status == AttendanceStatus.ABSENT_JUSTIFIED.value and not justification:
        raise FieldValidationError("justification", "Justification is required when status is 'absent_justified'.")
    if status == AttendanceStatus.ABSENT_JUSTIFIED.value and justification and len(justification) < 10:
        raise FieldValidationError("justification", "Justification must be at least 10 characters.")
    return status
