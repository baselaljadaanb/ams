from app.exceptions.base_exception import AppException


class BusinessException(AppException):
    def __init__(
        self,
        user_message: str = "Operation could not be completed.",
        log_message: str | None = None,
        status_code: int = 409,
        context: dict | None = None,
    ) -> None:
        super().__init__(
            user_message=user_message,
            log_message=log_message,
            status_code=status_code,
            context=context,
        )


class GroupNotEmptyError(BusinessException):
    def __init__(self, group_name: str, soldier_count: int) -> None:
        super().__init__(
            user_message=f"Cannot delete '{group_name}': {soldier_count} soldier(s) are still assigned.",
            log_message=f"Attempted to delete non-empty group '{group_name}' with {soldier_count} soldiers.",
            context={"group_name": group_name, "soldier_count": soldier_count},
        )


class DuplicateMilitaryNumberError(BusinessException):
    def __init__(self, military_number: str) -> None:
        super().__init__(
            user_message=f"Military number '{military_number}' is already in use.",
            log_message=f"Duplicate military number attempted: {military_number}.",
            context={"military_number": military_number},
        )


class AttendanceAlreadyRecordedError(BusinessException):
    def __init__(self, soldier_name: str, date: str) -> None:
        super().__init__(
            user_message=f"Attendance for {soldier_name} on {date} has already been recorded.",
            log_message=f"Duplicate attendance attempt for {soldier_name} on {date}.",
            context={"soldier_name": soldier_name, "date": date},
        )


class PastDateImmutableError(BusinessException):
    def __init__(self) -> None:
        super().__init__(
            user_message="Attendance records for past dates cannot be modified.",
            log_message="Attempted to modify a past attendance record.",
            status_code=422,
        )


class FutureDateNotAllowedError(BusinessException):
    def __init__(self) -> None:
        super().__init__(
            user_message="Attendance cannot be recorded for a future date.",
            log_message="Attempted to record attendance for a future date.",
            status_code=422,
        )


class GroupAlreadyHasLeaderError(BusinessException):
    def __init__(self, group_name: str) -> None:
        super().__init__(
            user_message=f"Group '{group_name}' already has a leader assigned.",
            log_message=f"Attempted to assign a second leader to group '{group_name}'.",
            context={"group_name": group_name},
        )
