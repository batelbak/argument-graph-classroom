"""Accounts and sessions (auth-and-debates REQ-AUTH-*)."""

import pytest
from sqlalchemy import select

from app.db import users

GOOD = {
    "display_name": "Dana",
    "email": "dana@example.org",
    "password": "secret123",
    "role": "FACILITATOR",
}


def test_req_auth_1_register_stores_hash_and_one_role(anon, db):  # type: ignore[no-untyped-def]
    assert anon.post("/api/auth/register", json=GOOD).status_code == 201
    with db.read() as conn:
        row = conn.execute(select(users)).one()
    assert row.role == "FACILITATOR" and row.password_hash.startswith("$argon2id$")
    assert "secret123" not in row.password_hash


@pytest.mark.parametrize(
    "field,value",
    [
        ("display_name", ""),
        ("display_name", "x" * 51),
        ("email", "not-an-email"),
        ("password", "short"),
        ("role", "ADMIN"),
    ],
)
def test_req_auth_2_invalid_field_creates_no_account(anon, db, field, value):  # type: ignore[no-untyped-def]
    r = anon.post("/api/auth/register", json={**GOOD, field: value})
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"
    assert field in r.json()["error"]["message"]
    with db.read() as conn:
        assert conn.execute(select(users)).first() is None


def test_req_auth_2_duplicate_email_rejected(anon):  # type: ignore[no-untyped-def]
    anon.post("/api/auth/register", json=GOOD)
    r = anon.post("/api/auth/register", json=GOOD)
    assert r.status_code == 422 and "email" in r.json()["error"]["message"]


def test_req_auth_3_privacy_notice_on_register_page(anon):  # type: ignore[no-untyped-def]
    page = anon.get("/register").text
    for item in ("What we store", "Who sees it", "end of the course semester", "team@example.com"):
        assert item in page
    assert "checkbox" not in page  # notice only, no acceptance box (requirements v1.2)


def test_req_auth_4_and_7_login_then_logout(make_user):  # type: ignore[no-untyped-def]
    c = make_user("noa@example.org")
    assert c.get("/api/me").status_code == 200
    old = c.cookies.get("db_session")
    assert c.post("/api/auth/logout").status_code == 204
    c.cookies.set("db_session", old)
    assert c.get("/api/me").status_code == 401


def test_req_auth_5_same_answer_for_unknown_email_and_wrong_password(anon):  # type: ignore[no-untyped-def]
    anon.post("/api/auth/register", json=GOOD)
    a = anon.post("/api/auth/login", json={"email": "nobody@example.org", "password": "secret123"})
    b = anon.post("/api/auth/login", json={"email": GOOD["email"], "password": "wrong-pass"})
    assert a.status_code == b.status_code == 401 and a.json() == b.json()


def test_req_auth_6_lock_after_five_failures(anon, clock):  # type: ignore[no-untyped-def]
    anon.post("/api/auth/register", json=GOOD)
    for _ in range(5):
        assert (
            anon.post("/api/auth/login", json={"email": GOOD["email"], "password": "wrong-pass"}).status_code
            == 401
        )
    r = anon.post("/api/auth/login", json={"email": GOOD["email"], "password": "secret123"})
    assert r.status_code == 429 and r.json()["error"]["code"] == "TOO_MANY_ATTEMPTS"
    clock.advance(minutes=15)
    assert (
        anon.post("/api/auth/login", json={"email": GOOD["email"], "password": "secret123"}).status_code
        == 200
    )


def test_req_auth_8_session_expires_after_60_idle_minutes(make_user, clock):  # type: ignore[no-untyped-def]
    c = make_user("noa@example.org")
    clock.advance(minutes=59)
    assert c.get("/api/me").status_code == 200
    clock.advance(minutes=60)
    assert c.get("/api/me").status_code == 401


def test_req_auth_9_protected_routes_need_a_session(anon):  # type: ignore[no-untyped-def]
    for path in ("/api/me", "/api/debates", "/api/debates/1", "/api/debates/1/result"):
        r = anon.get(path)
        assert r.status_code == 401 and r.json()["error"]["code"] == "UNAUTHENTICATED"
    page = anon.get("/debates", follow_redirects=False)
    assert page.status_code == 303 and page.headers["location"].startswith("/login")


def test_req_auth_10_email_case_insensitive(anon):  # type: ignore[no-untyped-def]
    anon.post("/api/auth/register", json={**GOOD, "email": "Dana@Example.ORG"})
    assert anon.post("/api/auth/register", json={**GOOD, "email": " dana@example.org "}).status_code == 422
    assert (
        anon.post("/api/auth/login", json={"email": "DANA@EXAMPLE.ORG", "password": "secret123"}).status_code
        == 200
    )


def test_req_auth_11_registration_rate_limit(anon, clock):  # type: ignore[no-untyped-def]
    for i in range(10):
        anon.post("/api/auth/register", json={**GOOD, "email": f"u{i}@example.org"})
    r = anon.post("/api/auth/register", json={**GOOD, "email": "u10@example.org"})
    assert r.status_code == 429
    clock.advance(minutes=15)
    assert anon.post("/api/auth/register", json={**GOOD, "email": "u11@example.org"}).status_code == 201
