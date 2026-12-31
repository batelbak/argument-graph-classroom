"""Arguments and weights (REQ-ARG-*)."""

import pytest


def _add(c, did, target, relation, text="An argument"):  # type: ignore[no-untyped-def]
    return c.post(
        f"/api/debates/{did}/arguments", json={"text": text, "target_id": target, "relation": relation}
    )


def test_req_arg_1_add_argument_defaults(debate):  # type: ignore[no-untyped-def]
    r = _add(debate["pro"], debate["id"], debate["claim"], "SUPPORT")
    assert r.status_code == 201 and r.json()["side"] == "PRO"
    arg = debate["owner"].get(f"/api/debates/{debate['id']}").json()["arguments"][0]
    assert arg["base_weight"] == 0.5 and arg["author"]["display_name"] == "pro"


@pytest.mark.parametrize("text,status", [("", 422), ("   ", 422), ("x" * 500, 201), ("x" * 501, 422)])
def test_req_arg_2_text_length(debate, text, status):  # type: ignore[no-untyped-def]
    assert _add(debate["pro"], debate["id"], debate["claim"], "SUPPORT", text).status_code == status


def test_req_arg_3_target_must_be_in_debate(debate):  # type: ignore[no-untyped-def]
    other = (
        debate["owner"].post("/api/debates", json={"title": "Other", "claim": "Other"}).json()["claim"]["id"]
    )
    for target in (other, 9999):
        r = _add(debate["pro"], debate["id"], target, "SUPPORT")
        assert r.status_code == 404 and r.json()["error"]["code"] == "TARGET_NOT_FOUND"


def test_req_arg_4_side_rule_through_api(debate):  # type: ignore[no-untyped-def]
    r = _add(debate["pro"], debate["id"], debate["claim"], "ATTACK")
    assert r.status_code == 422 and r.json()["error"]["code"] == "RELATION_NOT_ALLOWED"
    assert _add(debate["con"], debate["id"], debate["claim"], "ATTACK").status_code == 201


def test_req_arg_5_owner_forbidden_outsider_not_found(debate):  # type: ignore[no-untyped-def]
    assert _add(debate["owner"], debate["id"], debate["claim"], "SUPPORT").status_code == 403
    assert _add(debate["outsider"], debate["id"], debate["claim"], "SUPPORT").status_code == 404


def test_req_arg_7_edit_changes_text_only(chain):  # type: ignore[no-untyped-def]
    r = chain["pro"].patch(f"/api/debates/{chain['id']}/arguments/{chain['b']}", json={"text": "B edited"})
    assert r.status_code == 200
    arg = next(
        a
        for a in chain["owner"].get(f"/api/debates/{chain['id']}").json()["arguments"]
        if a["id"] == chain["b"]
    )
    assert arg["text"] == "B edited" and arg["base_weight"] == 0.6 and arg["relation"] == "SUPPORT"


def test_req_arg_8_only_author_edits_or_deletes(chain):  # type: ignore[no-untyped-def]
    url = f"/api/debates/{chain['id']}/arguments/{chain['l']}"
    for c in (chain["pro"], chain["owner"]):
        assert c.patch(url, json={"text": "x"}).status_code == 403
        assert c.delete(url).status_code == 403


def test_req_arg_9_and_10_delete_leaf_only(chain):  # type: ignore[no-untyped-def]
    did = chain["id"]
    r = chain["pro"].delete(f"/api/debates/{did}/arguments/{chain['b']}")
    assert r.status_code == 409 and r.json()["error"]["code"] == "HAS_CHILDREN"
    assert chain["con"].delete(f"/api/debates/{did}/arguments/{chain['l']}").status_code == 204
    assert [a["id"] for a in chain["owner"].get(f"/api/debates/{did}").json()["arguments"]] == [chain["b"]]


@pytest.mark.parametrize("weight", [0, 0.37, 1])
def test_req_arg_11_valid_weights(chain, weight):  # type: ignore[no-untyped-def]
    r = chain["owner"].put(f"/api/debates/{chain['id']}/nodes/{chain['b']}/weight", json={"weight": weight})
    assert r.status_code == 200 and r.json()["base_weight"] == weight


@pytest.mark.parametrize(
    "raw",
    [
        '{"weight": -0.01}',
        '{"weight": 1.01}',
        '{"weight": "0.5"}',
        '{"weight": true}',
        '{"weight": null}',
        '{"weight": NaN}',
        '{"weight": Infinity}',
        "{}",
    ],
)
def test_req_arg_12_invalid_weights(chain, raw):  # type: ignore[no-untyped-def]
    r = chain["owner"].put(
        f"/api/debates/{chain['id']}/nodes/{chain['b']}/weight",
        content=raw,
        headers={"content-type": "application/json"},
    )
    assert r.status_code == 422, raw


def test_req_arg_19_only_owner_sets_weights(chain):  # type: ignore[no-untyped-def]
    url = f"/api/debates/{chain['id']}/nodes/{chain['b']}/weight"
    assert chain["pro"].put(url, json={"weight": 0.9}).status_code == 403
    assert chain["other_fac"].put(url, json={"weight": 0.9}).status_code == 404


def test_req_arg_13_and_20_claim_weight_fixed(chain):  # type: ignore[no-untyped-def]
    r = chain["owner"].put(f"/api/debates/{chain['id']}/nodes/{chain['claim']}/weight", json={"weight": 0.8})
    assert r.status_code == 422 and r.json()["error"]["code"] == "CLAIM_WEIGHT_FIXED"


def test_req_arg_14_and_21_weights_hidden_until_close(chain):  # type: ignore[no-untyped-def]
    url = f"/api/debates/{chain['id']}"
    assert all("base_weight" not in a for a in chain["pro"].get(url).json()["arguments"])
    chain["owner"].post(f"{url}/close")
    assert all("base_weight" in a for a in chain["pro"].get(url).json()["arguments"])


def test_req_arg_22_limit_of_200(debate, app):  # type: ignore[no-untyped-def]
    from app.services import argument_service

    argument_service.MAX_ARGUMENTS, old = (
        2,
        argument_service.MAX_ARGUMENTS,
    )  # same rule, smaller limit for speed
    try:
        assert _add(debate["pro"], debate["id"], debate["claim"], "SUPPORT").status_code == 201
        assert _add(debate["pro"], debate["id"], debate["claim"], "SUPPORT").status_code == 201
        r = _add(debate["pro"], debate["id"], debate["claim"], "SUPPORT")
        assert r.status_code == 409 and r.json()["error"]["code"] == "LIMIT_REACHED"
    finally:
        argument_service.MAX_ARGUMENTS = old


def test_req_arg_15_graph_page_shows_all_nodes(chain):  # type: ignore[no-untyped-def]
    page = chain["pro"].get(f"/debates/{chain['id']}").text
    assert (
        'id="graph-data"' in page
        and "Supports" in page
        and "Attacks" in page
        and "Pro" in page
        and "Con" in page
    )


def test_req_arg_17_empty_graph_message(debate):  # type: ignore[no-untyped-def]
    assert "No arguments yet" in debate["pro"].get(f"/debates/{debate['id']}").text
