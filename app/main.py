"""FastAPI application factory and the `app` object for `uvicorn app.main:app`."""

import logging
from pathlib import Path
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import text

from app.config import Settings, get_settings
from app.db import Database
from app.services.argument_service import ArgumentService
from app.services.auth_service import AuthService
from app.services.clock import Clock, SystemClock
from app.services.debate_service import DebateService
from app.services.graph_query import GraphQuery
from app.services.rate_limiter import RateLimiter
from app.services.result_service import ResultService
from app.services.weight_service import WeightService
from app.web import api, errors, middleware, pages

HERE = Path(__file__).resolve().parent


def build_services(settings: Settings, db: Database, clock: Clock) -> SimpleNamespace:
    limiter = RateLimiter(clock)
    results = ResultService(db)
    return SimpleNamespace(
        settings=settings,
        db=db,
        clock=clock,
        limiter=limiter,
        results=results,
        auth=AuthService(db, clock, limiter),
        debates=DebateService(db, clock, results),
        arguments=ArgumentService(db, clock),
        weights=WeightService(db, clock),
        graph=GraphQuery(db),
    )


def create_app(
    settings: Settings | None = None, db: Database | None = None, clock: Clock | None = None
) -> FastAPI:
    settings = settings or get_settings()
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    # Uvicorn's access log starts with the client IP; it is replaced by our request log (system-design 4.2).
    logging.getLogger("uvicorn.access").disabled = True

    app = FastAPI(title="DebateBoard", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.svc = build_services(settings, db or Database(settings.database_url), clock or SystemClock())
    app.state.templates = Jinja2Templates(directory=HERE / "templates")
    app.state.templates.env.globals["contact_email"] = settings.contact_email
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")

    errors.install(app)
    middleware.install(app, settings.cookie_secure)
    app.include_router(api.router)
    app.include_router(pages.router)

    @app.get("/healthz", include_in_schema=False)
    def healthz() -> JSONResponse:
        try:
            with app.state.svc.db.read() as conn:
                conn.execute(text("SELECT 1"))
            return JSONResponse({"status": "ok"})
        except Exception:  # noqa: BLE001
            return JSONResponse({"status": "unavailable"}, status_code=503)

    return app


app = create_app()
