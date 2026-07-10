from app.exceptions.base_exception import AppException


class AuthenticationException(AppException):
    def __init__(
        self,
        user_message: str = "Authentication failed.",
        log_message: str | None = None,
        context: dict | None = None,
    ) -> None:
        super().__init__(
            user_message=user_message,
            log_message=log_message,
            status_code=401,
            context=context,
        )


class InvalidCredentialsError(AuthenticationException):
    def __init__(self, context: dict | None = None) -> None:
        super().__init__(
            user_message="Invalid email or password.",
            log_message="Login attempt with invalid credentials.",
            context=context,
        )


class AccountLockedError(AuthenticationException):
    def __init__(self, context: dict | None = None) -> None:
        super().__init__(
            user_message="Account temporarily locked due to too many failed attempts. Try again later.",
            log_message="Account locked due to rate limit exceeded.",
            context=context,
        )


class SessionExpiredError(AuthenticationException):
    def __init__(self) -> None:
        super().__init__(
            user_message="Your session has expired. Please log in again.",
            log_message="Session expired.",
        )
