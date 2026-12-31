"""Request dependencies in the precedence order of tech.md: 429, 401, CSRF 403, then body validation."""

import hmac
import json
import secrets

from fastapi import Request

from app.repositories.users import User
from app.services.auth_service import normalize_email
from app.services.errors import AppError

SESSION_COOKIE = "db_session"
CSRF_COOKIE = "db_csrf"
CSRF_HEADER = "X-CSRF-Token"
UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}


class LoginRedirect(Exception):
    """An HTML request without a session goes to the login page (REQ-AUTH-9)."""


def svc(request: Request):  # type: ignore[no-untyped-def]
    return request.app.state.svc


def new_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def _session_user(request: Request) -> User | None:
    if not hasattr(request.state, "user"):
        request.state.user = svc(request).auth.authenticate(request.cookies.get(SESSION_COOKIE))
    return request.state.user


def api_user(request: Request) -> User:
    user = _session_user(request)
    if user is None:
        raise AppError("UNAUTHENTICATED", 401, "Log in first.")
    return user


def page_user(request: Request) -> User:
    user = _session_user(request)
    if user is None:
        raise LoginRedirect()
    return user


def optional_user(request: Request) -> User | None:
    return _session_user(request)


async def csrf_check(request: Request) -> None:
    """Double-submit: the header (API, MCP) or form field (HTML) must equal the cookie (REQ-NFR-25)."""
    if request.method not in UNSAFE:
        return
    cookie = request.cookies.get(CSRF_COOKIE, "")
    sent = request.headers.get(CSRF_HEADER, "")
    if not sent and request.headers.get("content-type", "").startswith(
        ("application/x-www-form-urlencoded", "multipart/form-data")
    ):
        sent = str((await request.form()).get("csrf_token", ""))
    if not cookie or not sent or not hmac.compare_digest(cookie, sent):
        raise AppError("CSRF_INVALID", 403, "Missing or wrong CSRF token. Reload the page.")


async def _raw_email(request: Request) -> str | None:
    """Read the email from the raw body before validation, so a locked email gets 429 first."""
    ctype = request.headers.get("content-type", "")
    try:
        if ctype.startswith("application/json"):
            value = json.loads(await request.body() or b"{}").get("email")
        else:
            value = (await request.form()).get("email")
    except (ValueError, AttributeError):
        return None
    return normalize_email(value) if isinstance(value, str) and value.strip() else None


async def login_rate_limit(request: Request) -> None:
    email = await _raw_email(request)
    if email:
        svc(request).limiter.check_login(email)  # REQ-AUTH-6


def register_rate_limit(request: Request) -> None:
    client = request.client.host if request.client else "unknown"
    svc(request).limiter.hit_register(client)  # REQ-AUTH-11, counter in memory only
