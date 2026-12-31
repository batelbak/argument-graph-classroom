"""Shared fixtures: app on a temporary SQLite file, FakeClock, logged-in clients, the chain debate."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.db import Database
from app.main import create_app
from app.services.clock import FakeClock

PASSWORD = "secret123"


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def db(tmp_path) -> Database:  # type: ignore[no-untyped-def]
    database = Database("sqlite:///" + (tmp_path / "test.db").as_posix())
    database.create_all()
    return database


@pytest.fixture
def app(db: Database, clock: FakeClock, tmp_path):  # type: ignore[no-untyped-def]
    return create_app(Settings(database_url="sqlite:///" + (tmp_path / "test.db").as_posix()), db, clock)


def _client(app) -> TestClient:  # type: ignore[no-untyped-def]
    c = TestClient(app, raise_server_exceptions=False)
    c.headers["X-CSRF-Token"] = c.get("/api/csrf").json()["csrf_token"]
    return c


@pytest.fixture
def anon(app) -> TestClient:  # type: ignore[no-untyped-def]
    return _client(app)


@pytest.fixture
def make_user(app) -> Callable[..., TestClient]:  # type: ignore[no-untyped-def]
    def make(email: str, role: str = "PARTICIPANT", name: str | None = None) -> TestClient:
        c = _client(app)
        r = c.post(
            "/api/auth/register",
            json={
                "display_name": name or email.split("@")[0],
                "email": email,
                "password": PASSWORD,
                "role": role,
                "privacy_accepted": True,
            },
        )
        assert r.status_code == 201, r.text
        assert c.post("/api/auth/login", json={"email": email, "password": PASSWORD}).status_code == 200
        c.headers["X-CSRF-Token"] = c.cookies.get("db_csrf")
        return c

    return make


@pytest.fixture
def debate(make_user) -> dict:  # type: ignore[no-untyped-def]
    """Open debate with owner, Pro member, Con member and an outsider; no arguments yet."""
    owner = make_user("owner@example.org", "FACILITATOR")
    pro = make_user("pro@example.org")
    con = make_user("con@example.org")
    outsider = make_user("out@example.org")
    other_fac = make_user("fac2@example.org", "FACILITATOR")
    d = owner.post("/api/debates", json={"title": "Homework", "claim": "Homework should be optional"}).json()
    assert (
        owner.post(
            f"/api/debates/{d['id']}/members", json={"email": "pro@example.org", "side": "PRO"}
        ).status_code
        == 201
    )
    assert (
        owner.post(
            f"/api/debates/{d['id']}/members", json={"email": "con@example.org", "side": "CON"}
        ).status_code
        == 201
    )
    return {
        "id": d["id"],
        "claim": d["claim"]["id"],
        "owner": owner,
        "pro": pro,
        "con": con,
        "outsider": outsider,
        "other_fac": other_fac,
    }


@pytest.fixture
def chain(debate) -> dict:  # type: ignore[no-untyped-def]
    """The chain example of REQ-CALC-3: claim supported by B (0.6), B attacked by L (0.8)."""
    did = debate["id"]
    b = (
        debate["pro"]
        .post(
            f"/api/debates/{did}/arguments",
            json={"text": "B", "target_id": debate["claim"], "relation": "SUPPORT"},
        )
        .json()
    )
    lc = (
        debate["con"]
        .post(f"/api/debates/{did}/arguments", json={"text": "L", "target_id": b["id"], "relation": "ATTACK"})
        .json()
    )
    debate["owner"].put(f"/api/debates/{did}/nodes/{b['id']}/weight", json={"weight": 0.6})
    debate["owner"].put(f"/api/debates/{did}/nodes/{lc['id']}/weight", json={"weight": 0.8})
    return {**debate, "b": b["id"], "l": lc["id"]}
