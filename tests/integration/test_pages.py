"""HTML pages: the add-argument composer and the short graph labels (REQ-ARG-1, REQ-ARG-4, REQ-ARG-15)."""


def _compose(c, did, target, text):  # type: ignore[no-untyped-def]
    return c.post(
        f"/debates/{did}/arguments",
        data={"csrf_token": c.cookies.get("db_csrf"), "target_id": target, "text": text},
        follow_redirects=False,
    )


def test_req_arg_1_composer_sets_relation_by_side_rule(debate):  # type: ignore[no-untyped-def]
    did = debate["id"]
    assert _compose(debate["pro"], did, debate["claim"], "Pro on the claim").status_code == 303
    pro_arg = debate["owner"].get(f"/api/debates/{did}").json()["arguments"][0]
    assert pro_arg["relation"] == "SUPPORT" and pro_arg["side"] == "PRO"
    assert _compose(debate["con"], did, pro_arg["id"], "Con answers").status_code == 303
    con_arg = debate["owner"].get(f"/api/debates/{did}").json()["arguments"][1]
    assert con_arg["relation"] == "ATTACK" and con_arg["target_id"] == pro_arg["id"]


def test_req_arg_15_short_labels_and_key(chain):  # type: ignore[no-untyped-def]
    page = chain["pro"].get(f"/debates/{chain['id']}").text
    assert 'id="composer"' in page and "P1" in page and "C1" in page and "Argument key" in page
    assert '"label": "P1"' in page and '"label": "C1"' in page
    assert '"strength": null' in page  # strengths hidden from participants while open (REQ-CALC-8)
    owner_page = chain["owner"].get(f"/debates/{chain['id']}").text
    assert 'id="composer"' not in owner_page and '"strength": 0.12' in owner_page


def test_req_deb_3_owner_assigns_through_the_page(debate):  # type: ignore[no-untyped-def]
    did, owner = debate["id"], debate["owner"]
    page = owner.get(f"/debates/{did}").text
    assert f'action="/debates/{did}/members"' in page and "Add a participant to the debate" in page
    r = owner.post(
        f"/debates/{did}/members",
        data={"csrf_token": owner.cookies.get("db_csrf"), "email": "out@example.org", "side": "CON"},
        follow_redirects=True,
    )
    assert "The participant was added to the team" in r.text and "out" in r.text
    assert [
        m["side"] for m in owner.get(f"/api/debates/{did}").json()["members"] if m["display_name"] == "out"
    ] == ["CON"]
