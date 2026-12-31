"""One error shape for /api, an error page for HTML (tech.md)."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse, Response
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.domain.dfquad import EngineInputError
from app.services.errors import AppError
from app.web.security import LoginRedirect

log = logging.getLogger("debateboard")

MESSAGES = {
    "VALIDATION_ERROR": "Some fields are not valid.",
    "NOT_FOUND": "The page or the debate was not found.",
    "FORBIDDEN": "You are not allowed to do this.",
    "DEBATE_CLOSED": "The debate is closed and cannot change.",
    "UNAUTHENTICATED": "Please log in first.",
    "CSRF_INVALID": "The form expired. Reload the page and try again.",
    "TOO_MANY_ATTEMPTS": "Too many attempts. Try again in 15 minutes.",
    "INVALID_CREDENTIALS": "The email or password is wrong.",
    "TARGET_NOT_FOUND": "The argument you are answering is not in this debate.",
    "RELATION_NOT_ALLOWED": "Your team cannot use this relation here.",
    "CLAIM_WEIGHT_FIXED": "The weight of the central claim is fixed at 0.5.",
    "GRAPH_INVALID": "This would break the argument tree.",
    "HAS_CHILDREN": "An argument that has replies cannot be deleted.",
    "ALREADY_MEMBER": "This participant is already in a team in this debate.",
    "USER_NOT_FOUND": "No registered participant has this email.",
    "LIMIT_REACHED": "This debate already has 200 arguments.",
    "RESULT_NOT_PUBLISHED": "The result is published when the facilitator closes the debate.",
    "PAYLOAD_TOO_LARGE": "The request is too large.",
    "SERVICE_UNAVAILABLE": "The service is not available right now. Try again in a moment.",
    "INTERNAL_ERROR": "Something went wrong. Nothing was changed.",
}

def is_api(request: Request) -> bool:
    return request.url.path.startswith("/api/")


def error_response(request: Request, code: str, status: int, message: str) -> Response:
    if is_api(request):
        return JSONResponse({"error": {"code": code, "message": message}}, status_code=status)
    templates = request.app.state.templates
    return templates.TemplateResponse(
        request, "error.html", {"code": code, "message": MESSAGES.get(code, message)}, status_code=status
    )


def install(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(request: Request, exc: AppError) -> Response:
        return error_response(request, exc.code, exc.status, exc.message)

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError) -> Response:
        fields = sorted({str(e["loc"][-1]) if len(e["loc"]) > 1 else str(e["loc"][0]) for e in exc.errors()})
        return error_response(request, "VALIDATION_ERROR", 422, "Invalid fields: " + ", ".join(fields))

    @app.exception_handler(LoginRedirect)
    async def _login(request: Request, _exc: LoginRedirect) -> Response:
        return RedirectResponse(f"/login?next={request.url.path}", status_code=303)

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException) -> Response:
        code = {404: "NOT_FOUND", 405: "NOT_FOUND"}.get(exc.status_code, "INTERNAL_ERROR")
        return error_response(request, code, exc.status_code, str(exc.detail))

    @app.exception_handler(OperationalError)
    async def _db_down(request: Request, _exc: OperationalError) -> Response:
        log.error("database unavailable")
        return error_response(request, "SERVICE_UNAVAILABLE", 503, "The database is not available.")

    @app.exception_handler(EngineInputError)
    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception) -> Response:
        log.error(
            "unexpected error: %s", type(exc).__name__
        )  # no stack trace or request data in the response
        return error_response(request, "INTERNAL_ERROR", 500, "Something went wrong. Nothing was changed.")
