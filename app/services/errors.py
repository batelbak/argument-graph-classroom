"""Application errors (tech.md: error shape and precedence)."""


class AppError(Exception):
    def __init__(self, code: str, status: int, message: str, fields: list[str] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.status = status
        self.message = message
        self.fields = fields or []


def not_found() -> AppError:
    return AppError("NOT_FOUND", 404, "Not found.")


def forbidden(message: str = "You are not allowed to do this.") -> AppError:
    return AppError("FORBIDDEN", 403, message)


def debate_closed() -> AppError:
    return AppError("DEBATE_CLOSED", 409, "The debate is closed and cannot change.")


def validation(fields: list[str]) -> AppError:
    return AppError("VALIDATION_ERROR", 422, "Invalid fields: " + ", ".join(fields), fields)
