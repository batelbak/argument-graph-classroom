"""Debates: create, assign, list, visibility, close (REQ-DEB-*)."""

import threading

from app.domain.dfquad import compute


def test_req_deb_1_create_debate(make_user):  # type: ignore[no-untyped-def]
    f = make_user("f@example.org", "FACILITATOR")
    d = f.post("/api/debates", json={"title": "T", "claim": "C"}).json()
    view = f.get(f"/api/debates/{d['id']}").json()
    assert view["status"] == "OPEN" and view["my_role"] == "OWNER" and view["arguments"] == []
    assert f.get("/api/debates").json()[0]["id"] == d["id"]


def test_req_deb_2_invalid_values(make_user):  # type: ignore[no-untyped-def]
    f = make_user("f@example.org", "FACILITATOR")
    for body in (
        {"title": "", "claim": "C"},
        {"title": "x" * 101, "claim": "C"},
        {"title": "T", "claim": " "},
        {"title": "T", "claim": "x" * 501},
    ):
        assert f.post("/api/debates", json=body).status_code == 422
    assert f.post("/api/debates", json={"title": "x" * 100, "claim": "x" * 500}).status_code == 201


def test_req_deb_13_participant_cannot_create(make_user):  # type: ignore[no-untyped-def]
    p = make_user("p@example.org")
    assert p.post("/api/debates", json={"title": "T", "claim": "C"}).status_code == 403


def test_req_deb_3_assigned_participant_sees_debate(debate):  # type: ignore[no-untyped-def]
    assert [d["id"] for d in debate["pro"].get("/api/debates").json()] == [debate["id"]]


def test_req_deb_4_unknown_or_facilitator_email(debate):  # type: ignore[no-untyped-def]
    for email in ("ghost@example.org", "fac2@example.org"):
        r = debate["owner"].post(f"/api/debates/{debate['id']}/members", json={"email": email, "side": "PRO"})
        assert r.status_code == 404 and r.json()["error"]["code"] == "USER_NOT_FOUND"


def test_req_deb_14_double_assignment(debate):  # type: ignore[no-untyped-def]
    r = debate["owner"].post(
        f"/api/debates/{debate['id']}/members", json={"email": "pro@example.org", "side": "CON"}
    )
    assert r.status_code == 409 and r.json()["error"]["code"] == "ALREADY_MEMBER"


def test_req_deb_15_member_cannot_assign_or_close(debate):  # type: ignore[no-untyped-def]
    did = debate["id"]
    assert (
        debate["pro"]
        .post(f"/api/debates/{did}/members", json={"email": "out@example.org", "side": "PRO"})
        .status_code
        == 403
    )
    assert debate["pro"].post(f"/api/debates/{did}/close").status_code == 403


def test_req_deb_5_and_17_list_order_and_filter(make_user):  # type: ignore[no-untyped-def]
    f = make_user("f@example.org", "FACILITATOR")
    first = f.post("/api/debates", json={"title": "First", "claim": "C"}).json()["id"]
    second = f.post("/api/debates", json={"title": "Second", "claim": "C"}).json()["id"]
    f.post(f"/api/debates/{first}/close")
    assert [d["id"] for d in f.get("/api/debates").json()] == [second, first]
    assert [d["id"] for d in f.get("/api/debates?status=CLOSED").json()] == [first]
    assert [d["id"] for d in f.get("/api/debates?status=OPEN").json()] == [second]


def test_req_deb_16_non_member_gets_same_404_as_missing(debate):  # type: ignore[no-untyped-def]
    for path in ("", "/result"):
        a = debate["outsider"].get(f"/api/debates/{debate['id']}{path}")
        b = debate["outsider"].get(f"/api/debates/9999{path}")
        assert a.status_code == b.status_code == 404 and a.json() == b.json()
    assert debate["outsider"].get(f"/debates/{debate['id']}").status_code == 404


def test_req_deb_7_close_stores_result(chain):  # type: ignore[no-untyped-def]
    r = chain["owner"].post(f"/api/debates/{chain['id']}/close").json()
    assert r["preview"] is False and r["winner"] == "PRO" and abs(r["claim_strength"] - 0.56) <= 1e-9
    assert chain["owner"].get(f"/api/debates/{chain['id']}").json()["status"] == "CLOSED"


def test_req_deb_9_close_failure_keeps_debate_open(chain, app, monkeypatch):  # type: ignore[no-untyped-def]
    def broken(rows):  # type: ignore[no-untyped-def]
        raise RuntimeError("engine failure")

    monkeypatch.setattr(app.state.svc.results, "build_snapshot", broken)
    r = chain["owner"].post(f"/api/debates/{chain['id']}/close")
    assert r.status_code == 500 and "Traceback" not in r.text
    assert chain["owner"].get(f"/api/debates/{chain['id']}").json()["status"] == "OPEN"


def test_req_deb_10_closed_debate_is_read_only(chain):  # type: ignore[no-untyped-def]
    did, o = chain["id"], chain["owner"]
    o.post(f"/api/debates/{did}/close")
    calls = [
        chain["pro"].post(
            f"/api/debates/{did}/arguments",
            json={"text": "x", "target_id": chain["claim"], "relation": "SUPPORT"},
        ),
        chain["pro"].patch(f"/api/debates/{did}/arguments/{chain['b']}", json={"text": "x"}),
        chain["con"].delete(f"/api/debates/{did}/arguments/{chain['l']}"),
        o.put(f"/api/debates/{did}/nodes/{chain['b']}/weight", json={"weight": 0.1}),
        o.post(f"/api/debates/{did}/members", json={"email": "out@example.org", "side": "PRO"}),
        o.post(f"/api/debates/{did}/close"),
    ]
    assert all(c.status_code == 409 and c.json()["error"]["code"] == "DEBATE_CLOSED" for c in calls)


def test_req_deb_11_closed_page_has_no_edit_controls(chain):  # type: ignore[no-untyped-def]
    chain["owner"].post(f"/api/debates/{chain['id']}/close")
    page = chain["pro"].get(f"/debates/{chain['id']}").text
    assert '/arguments"' not in page and "/weight" not in page and "close-dialog" not in page


def test_req_deb_12_concurrent_add_and_close(chain, app):  # type: ignore[no-untyped-def]
    did = chain["id"]
    t = threading.Thread(
        target=lambda: chain["pro"].post(
            f"/api/debates/{did}/arguments",
            json={"text": "late", "target_id": chain["claim"], "relation": "SUPPORT"},
        )
    )
    t.start()
    chain["owner"].post(f"/api/debates/{did}/close")
    t.join()
    stored = chain["owner"].get(f"/api/debates/{did}/result").json()
    from app.repositories import nodes as node_repo
    from app.services.result_service import _engine_nodes

    with app.state.svc.db.read() as conn:
        fresh = compute(_engine_nodes(node_repo.all_for(conn, did)))
    assert abs(stored["claim_strength"] - fresh.claim_strength) <= 1e-9
    assert len(stored["nodes"]) == len(fresh.nodes)
