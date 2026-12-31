"""Cross-cutting checks (REQ-NFR-*)."""

import logging

import pytest


def test_req_nfr_5_bad_input_never_5xx(debate):  # type: ignore[no-untyped-def]
    did, c = debate["id"], debate["pro"]
    bodies = [
        "",
        "[]",
        '{"text": 5}',
        '{"unknown": 1}',
        r'{"text": "\u0000\ud83d\ude00", "target_id": 1, "relation": "X"}',
    ]
    for path in (f"/api/debates/{did}/arguments", "/api/debates", f"/api/debates/{did}/members"):
        for raw in bodies:
            r = c.post(path, content=raw, headers={"content-type": "application/json"})
            assert r.status_code < 500 and "error" in r.json(), (path, raw)


def test_req_nfr_7_and_26_no_password_or_text_in_logs(make_user, caplog):  # type: ignore[no-untyped-def]
    caplog.set_level(logging.DEBUG)
    c = make_user("noa@example.org")
    c.get("/api/me")
    joined = "\n".join(r.getMessage() for r in caplog.records)
    assert "secret123" not in joined and c.cookies.get("db_session") not in joined
    assert "testclient" not in joined  # the client address is not logged
    assert logging.getLogger("uvicorn.access").disabled


def test_req_nfr_8_cookie_flags(anon):  # type: ignore[no-untyped-def]
    anon.post(
        "/api/auth/register",
        json={
            "display_name": "D",
            "email": "d@example.org",
            "password": "secret123",
            "role": "PARTICIPANT",
            "privacy_accepted": True,
        },
    )
    r = anon.post("/api/auth/login", json={"email": "d@example.org", "password": "secret123"})
    session = next(h for h in r.headers.get_list("set-cookie") if h.startswith("db_session="))
    assert "HttpOnly" in session and "samesite=lax" in session.lower()


def test_req_nfr_10_user_text_is_escaped(debate):  # type: ignore[no-untyped-def]
    debate["pro"].post(
        f"/api/debates/{debate['id']}/arguments",
        json={"text": "<script>alert(1)</script>", "target_id": debate["claim"], "relation": "SUPPORT"},
    )
    page = debate["pro"].get(f"/debates/{debate['id']}").text
    assert "<script>alert(1)</script>" not in page and "&lt;script&gt;alert(1)&lt;/script&gt;" in page


def test_req_nfr_11_sql_text_stored_literally(debate):  # type: ignore[no-untyped-def]
    text = "' OR 1=1 --"
    debate["pro"].post(
        f"/api/debates/{debate['id']}/arguments",
        json={"text": text, "target_id": debate["claim"], "relation": "SUPPORT"},
    )
    args = debate["pro"].get(f"/api/debates/{debate['id']}").json()["arguments"]
    assert [a["text"] for a in args] == [text]


def test_req_nfr_15_hebrew_rtl(anon):  # type: ignore[no-untyped-def]
    for path in ("/login", "/register"):
        assert '<html lang="he" dir="rtl">' in anon.get(path).text


def test_req_nfr_25_csrf_required(make_user):  # type: ignore[no-untyped-def]
    f = make_user("f@example.org", "FACILITATOR")
    for token in ("", "wrong"):
        f.headers["X-CSRF-Token"] = token
        r = f.post("/api/debates", json={"title": "T", "claim": "C"})
        assert r.status_code == 403 and r.json()["error"]["code"] == "CSRF_INVALID"


def test_req_nfr_27_no_third_party_scripts(debate):  # type: ignore[no-untyped-def]
    page = debate["pro"].get(f"/debates/{debate['id']}").text
    assert "http://" not in page.split("<main")[0] and "https://" not in page.split("<main")[0]
    assert 'src="/static/vendor/cytoscape' in page


def test_req_nfr_29_body_over_100kb(debate):  # type: ignore[no-untyped-def]
    r = debate["pro"].post(
        f"/api/debates/{debate['id']}/arguments",
        content="x" * (101 * 1024),
        headers={"content-type": "application/json"},
    )
    assert r.status_code == 413 and r.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"


@pytest.mark.parametrize(
    "who,body,status",
    [
        ("pro", {"weight": 5}, 422),
        ("outsider", {"weight": 0.5}, 404),
        ("pro", {"weight": 0.5}, 403),
    ],
)
def test_req_nfr_30_error_precedence(chain, who, body, status):  # type: ignore[no-untyped-def]
    chain["owner"].post(f"/api/debates/{chain['id']}/close")
    r = chain[who].put(f"/api/debates/{chain['id']}/nodes/{chain['b']}/weight", json=body)
    assert r.status_code == status


def test_req_nfr_28_database_unavailable(chain, app, monkeypatch):  # type: ignore[no-untyped-def]
    from sqlalchemy.exc import OperationalError

    def down(*_a, **_k):  # type: ignore[no-untyped-def]
        raise OperationalError("SELECT", {}, Exception("locked"))

    monkeypatch.setattr(app.state.svc.graph, "debate_view", down)
    r = chain["pro"].get(f"/api/debates/{chain['id']}")
    assert r.status_code == 503 and r.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


def test_req_nfr_24_secure_cookie_when_https(db, clock, tmp_path):  # type: ignore[no-untyped-def]
    from fastapi.testclient import TestClient

    from app.config import Settings
    from app.main import create_app

    url = "sqlite:///" + (tmp_path / "test.db").as_posix()
    c = TestClient(
        create_app(Settings(database_url=url, cookie_secure=True), db, clock), base_url="https://testserver"
    )
    c.headers["X-CSRF-Token"] = c.get("/api/csrf").json()["csrf_token"]
    c.post(
        "/api/auth/register",
        json={
            "display_name": "D",
            "email": "d@example.org",
            "password": "secret123",
            "role": "PARTICIPANT",
            "privacy_accepted": True,
        },
    )
    r = c.post("/api/auth/login", json={"email": "d@example.org", "password": "secret123"})
    session = next(h for h in r.headers.get_list("set-cookie") if h.startswith("db_session="))
    assert "Secure" in session
