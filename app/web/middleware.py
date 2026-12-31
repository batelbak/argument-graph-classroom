"""Body size limit, request log, CSRF cookie (system-design.md 4.2)."""

import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.web.security import CSRF_COOKIE, new_csrf_token

MAX_BODY = 100 * 1024  # A-16
log = logging.getLogger("debateboard.requests")


class BodySizeLimit:
    """Pure ASGI middleware: rejects bodies over 100 KB before the app reads them (REQ-NFR-29)."""

    def __init__(self, app) -> None:  # type: ignore[no-untyped-def]
        self.app = app

    async def __call__(self, scope, receive, send):  # type: ignore[no-untyped-def]
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        length = dict(scope["headers"]).get(b"content-length")
        too_big = length is not None and length.isdigit() and int(length) > MAX_BODY
        chunks: list[dict] = []
        if not too_big and scope["method"] in ("POST", "PUT", "PATCH", "DELETE"):
            size, more = 0, True
            while more:
                message = await receive()
                chunks.append(message)
                size += len(message.get("body", b""))
                more = message.get("more_body", False)
                if size > MAX_BODY:
                    too_big = True
                    break
        if too_big:
            response = JSONResponse(
                {
                    "error": {
                        "code": "PAYLOAD_TOO_LARGE",
                        "message": "The request body is larger than 100 KB.",
                    }
                },
                status_code=413,
            )
            return await response(scope, receive, send)
        if not chunks:
            return await self.app(scope, receive, send)

        async def replay():  # type: ignore[no-untyped-def]
            return chunks.pop(0) if chunks else await receive()

        return await self.app(scope, replay, send)


def install(app: FastAPI, cookie_secure: bool) -> None:
    @app.middleware("http")
    async def csrf_cookie_and_log(request: Request, call_next):  # type: ignore[no-untyped-def]
        start = time.perf_counter()
        request_id = uuid.uuid4().hex[:8]
        token = request.cookies.get(CSRF_COOKIE)
        request.state.csrf_token = token or new_csrf_token()
        response = await call_next(request)
        if not token and CSRF_COOKIE not in response.headers.get("set-cookie", ""):
            response.set_cookie(
                CSRF_COOKIE, request.state.csrf_token, samesite="lax", secure=cookie_secure, httponly=False
            )
        route = request.scope.get("route")
        # No client IP, query string, body or cookies in the log (REQ-NFR-26, REQ-NFR-13).
        log.info(
            "%s %s %s %.1fms id=%s",
            request.method,
            getattr(route, "path", "unmatched"),
            response.status_code,
            (time.perf_counter() - start) * 1000,
            request_id,
        )
        return response

    app.add_middleware(BodySizeLimit)
