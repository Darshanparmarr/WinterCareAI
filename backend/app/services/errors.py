"""Domain errors raised by services. main.py maps them to HTTP responses, so the
business logic stays independent of FastAPI."""


class DomainError(Exception):
    status_code = 400

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotFoundError(DomainError):
    status_code = 404


class PermissionDeniedError(DomainError):
    status_code = 403


class ConflictError(DomainError):
    """The action is not allowed in the object's current state."""

    status_code = 409
