from app.exceptions.base_exception import AppException


class ValidationException(AppException):
    def __init__(
        self,
        user_message: str = "Validation failed.",
        log_message: str | None = None,
        context: dict | None = None,
    ) -> None:
        super().__init__(
            user_message=user_message,
            log_message=log_message,
            status_code=400,
            context=context,
        )


class FieldValidationError(ValidationException):
    def __init__(
        self,
        field: str,
        message: str,
        code: str = "invalid",
        context: dict | None = None,
    ) -> None:
        super().__init__(
            user_message=message,
            log_message=f"Validation error on '{field}': {message}",
            context={**(context or {}), "field": field, "code": code},
        )
        self.field = field
        self.code = code


class CrossFieldValidationError(ValidationException):
    def __init__(
        self,
        message: str,
        fields: list[str] | None = None,
        context: dict | None = None,
    ) -> None:
        super().__init__(
            user_message=message,
            log_message=f"Cross-field validation error: {message}",
            context={**(context or {}), "fields": fields or []},
        )
        self.fields = fields or []
