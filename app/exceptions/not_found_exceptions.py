from app.exceptions.base_exception import AppException


class NotFoundException(AppException):
    def __init__(
        self,
        user_message: str = "Resource not found.",
        log_message: str | None = None,
        context: dict | None = None,
    ) -> None:
        super().__init__(
            user_message=user_message,
            log_message=log_message,
            status_code=404,
            context=context,
        )


class EntityNotFoundError(NotFoundException):
    def __init__(
        self,
        entity_type: str,
        entity_id: str | None = None,
        context: dict | None = None,
    ) -> None:
        message = f"{entity_type} not found."
        if entity_id:
            message = f"{entity_type} with id '{entity_id}' not found."

        super().__init__(
            user_message=message,
            log_message=message,
            context={**(context or {}), "entity_type": entity_type, "entity_id": entity_id},
        )
        self.entity_type = entity_type
        self.entity_id = entity_id
