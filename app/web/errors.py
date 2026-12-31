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

HEBREW = {
    "VALIDATION_ERROR": "חלק מהשדות אינם תקינים.",
    "NOT_FOUND": "הדף או הדיון לא נמצאו.",
    "FORBIDDEN": "אין לך הרשאה לפעולה הזו.",
    "DEBATE_CLOSED": "הדיון סגור ולא ניתן לשנות אותו.",
    "UNAUTHENTICATED": "צריך להתחבר קודם.",
    "CSRF_INVALID": "פג תוקף הטופס. רעננו את הדף ונסו שוב.",
    "TOO_MANY_ATTEMPTS": "יותר מדי ניסיונות. נסו שוב בעוד 15 דקות.",
    "INVALID_CREDENTIALS": "האימייל או הסיסמה שגויים.",
    "TARGET_NOT_FOUND": "הטיעון שאליו מגיבים לא נמצא בדיון.",
    "RELATION_NOT_ALLOWED": "הקבוצה שלך לא יכולה להשתמש בקשר הזה כאן.",
    "CLAIM_WEIGHT_FIXED": "המשקל של הטענה המרכזית קבוע (0.5).",
    "GRAPH_INVALID": "הפעולה הייתה שוברת את מבנה העץ.",
    "HAS_CHILDREN": "אי אפשר למחוק טיעון שיש לו תגובות.",
    "ALREADY_MEMBER": "המשתתף כבר משויך לקבוצה בדיון הזה.",
    "USER_NOT_FOUND": "אין משתתף רשום עם האימייל הזה.",
    "LIMIT_REACHED": "בדיון כבר יש 200 טיעונים.",
    "RESULT_NOT_PUBLISHED": "התוצאה תפורסם כשהמנחה יסגור את הדיון.",
    "PAYLOAD_TOO_LARGE": "הבקשה גדולה מדי.",
    "SERVICE_UNAVAILABLE": "המערכת לא זמינה כרגע. נסו שוב בעוד רגע.",
    "INTERNAL_ERROR": "אירעה שגיאה. הפעולה לא בוצעה.",
}


def is_api(request: Request) -> bool:
    return request.url.path.startswith("/api/")


def error_response(request: Request, code: str, status: int, message: str) -> Response:
    if is_api(request):
        return JSONResponse({"error": {"code": code, "message": message}}, status_code=status)
    templates = request.app.state.templates
    return templates.TemplateResponse(
        request, "error.html", {"code": code, "message": HEBREW.get(code, message)}, status_code=status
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
