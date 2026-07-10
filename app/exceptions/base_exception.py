class AppException(Exception):
    def __init__(
        self,
        user_message: str = "An unexpected error occurred.",
        log_message: str | None = None,
        status_code: int = 500,
        context: dict | None = None,
    ) -> None:
        self.user_message = user_message
        self.log_message = log_message or user_message
        self.status_code = status_code
        self.context = context or {}
        super().__init__(self.log_message)
