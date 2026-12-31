"""Result visibility, snapshot and explanation (REQ-CALC-7 to 14)."""

from sqlalchemy import select

from app.db import results


def test_req_calc_7_preview_is_not_stored(chain, db):  # type: ignore[no-untyped-def]
    r = chain["owner"].get(f"/api/debates/{chain['id']}/result").json()
    assert r["preview"] is True and abs(r["claim_strength"] - 0.56) <= 1e-9
    with db.read() as conn:
        assert conn.execute(select(results)).first() is None


def test_req_calc_8_participant_waits_for_close(chain):  # type: ignore[no-untyped-def]
    url = f"/api/debates/{chain['id']}/result"
    r = chain["pro"].get(url)
    assert r.status_code == 403 and r.json()["error"]["code"] == "RESULT_NOT_PUBLISHED"
    assert chain["pro"].get(f"/debates/{chain['id']}/result").status_code == 403
    chain["owner"].post(f"/api/debates/{chain['id']}/close")
    assert chain["pro"].get(url).status_code == 200


def test_req_calc_9_and_14_stored_values_survive_engine_change(chain, app, monkeypatch):  # type: ignore[no-untyped-def]
    chain["owner"].post(f"/api/debates/{chain['id']}/close")
    import app.services.result_service as rs

    monkeypatch.setattr(
        rs, "compute", lambda nodes: (_ for _ in ()).throw(AssertionError("must not recalculate"))
    )
    r = chain["pro"].get(f"/api/debates/{chain['id']}/result").json()
    assert abs(r["claim_strength"] - 0.56) <= 1e-9 and r["winner"] == "PRO"


def test_req_calc_10_and_11_explanation_fields(chain):  # type: ignore[no-untyped-def]
    r = chain["owner"].get(f"/api/debates/{chain['id']}/result").json()
    nodes = {n["id"]: n for n in r["nodes"]}
    assert nodes[chain["claim"]]["children"] == [chain["b"]]
    assert abs(nodes[chain["b"]]["impact"] - 0.06) <= 1e-9 and abs(nodes[chain["l"]]["impact"] + 0.48) <= 1e-9
    page = chain["owner"].get(f"/debates/{chain['id']}/result").text
    assert "<details>" in page and "+0.060" in page and "0.560" in page


def test_req_calc_12_participant_feedback(chain):  # type: ignore[no-untyped-def]
    chain["owner"].post(f"/api/debates/{chain['id']}/close")
    fb = chain["pro"].get(f"/api/debates/{chain['id']}/result").json()["my_feedback"]
    assert fb == [
        {
            "argument_id": chain["b"],
            "status": "WEAKENED",
            "attackers": [{"id": chain["l"], "text": "L", "strength": 0.8}],
        }
    ]


def test_req_calc_13_transparency_statement(chain):  # type: ignore[no-untyped-def]
    page = chain["owner"].get(f"/debates/{chain['id']}/result").text
    assert "not an objective judgment" in page and "DF-QuAD" in page and "KR 2016" in page


def test_req_calc_13_calculation_of_the_claim_shown(chain):  # type: ignore[no-untyped-def]
    page = chain["owner"].get(f"/debates/{chain['id']}/result").text
    assert "How the final strength was calculated" in page
    assert "τ = 0.500" in page and "1 − (1 − 0.120) = 0.120" in page  # vs from the one supporter B (P1)
    assert "0.500 + 0.500·(0.120 − 0.000) = 0.560" in page
    assert "not an objective judgment" in page and "KR 2016" in page
