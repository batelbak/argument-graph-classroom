"""Quality gates that are cheap to automate in the beta (REQ-NFR-*, REQ-DEB-6, 8, REQ-ARG-16, REQ-MCP-3)."""

import importlib.util
import re
import time
from pathlib import Path

import pytest
from sqlalchemy import select

from app.db import debates, metadata, results
from app.domain.dfquad import EngineNode, compute
from app.domain.model import Relation

ROOT = Path(__file__).resolve().parents[2]


def test_req_deb_6_only_members_view(chain):  # type: ignore[no-untyped-def]
    url = f"/api/debates/{chain['id']}"
    assert all(chain[w].get(url).status_code == 200 for w in ("owner", "pro", "con"))
    assert all(chain[w].get(url).status_code == 404 for w in ("outsider", "other_fac"))


def test_req_deb_8_close_confirmation_text(chain):  # type: ignore[no-untyped-def]
    page = chain["owner"].get(f"/debates/{chain['id']}").text
    assert (
        '<dialog id="close-dialog"' in page
        and "This cannot be undone" in page
        and "the result will be shown" in page
    )


def test_req_arg_16_labels_not_only_color(chain):  # type: ignore[no-untyped-def]
    page = chain["pro"].get(f"/debates/{chain['id']}").text
    for label in ("▲ Pro", "▼ Con", "＋ Supports", "✕ Attacks", "dashed line = attacks"):
        assert label in page
    js = (ROOT / "app/static/graph_view.js").read_text(encoding="utf-8")
    assert '"line-style": "dashed"' in js and '"shape": "hexagon"' in js


def test_req_mcp_3_no_secrets_in_mcp_code_or_config():
    code = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "mcp_server").glob("*.py"))
    assert not re.search(r"(PASSWORD|password)\s*=\s*['\"]", code)
    config = ROOT / ".kiro/settings/mcp.json"
    if config.exists():
        assert "PASSWORD" not in config.read_text(encoding="utf-8")


@pytest.mark.perf
@pytest.mark.parametrize("shape", ["deep", "wide"])
def test_req_nfr_1_200_arguments_under_one_second(shape):  # type: ignore[no-untyped-def]
    nodes = [EngineNode(1, 0.5, None, None)]
    for i in range(2, 202):
        target = i - 1 if shape == "deep" else 1
        nodes.append(
            EngineNode(i, 0.3 + (i % 7) / 10, target, Relation.ATTACK if i % 2 else Relation.SUPPORT)
        )
    slowest = 0.0
    for _ in range(10):
        start = time.perf_counter()
        compute(nodes)
        slowest = max(slowest, time.perf_counter() - start)
    assert slowest < 1.0


def test_req_nfr_6_failure_while_storing_rolls_back(chain, app, db, monkeypatch):  # type: ignore[no-untyped-def]
    import app.services.debate_service as ds

    def broken_store(*_a, **_k):  # type: ignore[no-untyped-def]
        raise RuntimeError("disk full")

    monkeypatch.setattr(ds.result_repo, "store", broken_store)
    assert chain["owner"].post(f"/api/debates/{chain['id']}/close").status_code == 500
    with db.read() as conn:
        assert conn.execute(select(debates.c.status)).scalar() == "OPEN"
        assert conn.execute(select(results)).first() is None


ENDPOINTS = [  # (method, path, body, expected per actor: anonymous, outsider, member participant, owner)
    ("GET", "", None, (401, 404, 200, 200)),
    ("GET", "/result", None, (401, 404, 403, 200)),
    ("POST", "/members", {"email": "out@example.org", "side": "PRO"}, (401, 404, 403, 201)),
    ("PUT", "/nodes/{b}/weight", {"weight": 0.4}, (401, 404, 403, 200)),
    (
        "POST",
        "/arguments",
        {"text": "m", "target_id": "{claim}", "relation": "SUPPORT"},
        (401, 404, 201, 403),
    ),
]


@pytest.mark.parametrize("method,path,body,expected", ENDPOINTS)
def test_req_nfr_9_authorization_matrix(chain, anon, method, path, body, expected):  # type: ignore[no-untyped-def]
    url = f"/api/debates/{chain['id']}" + path.format(b=chain["b"])
    if body and body.get("target_id") == "{claim}":
        body = {**body, "target_id": chain["claim"]}
    for actor, status in zip((anon, chain["outsider"], chain["pro"], chain["owner"]), expected, strict=True):
        assert actor.request(method, url, json=body).status_code == status, (method, path, status)


def test_req_nfr_12_env_files_are_ignored():
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".env" in ignore
    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert "change-me" in example and "argon2" not in example


def test_req_nfr_13_only_allowed_personal_data_columns():
    personal = {"display_name", "email", "password_hash", "role"}
    user_columns = {c.name for c in metadata.tables["users"].columns}
    assert user_columns - {"id", "created_at"} == personal
    for table in metadata.tables.values():
        assert not {"ip", "ip_address", "phone", "national_id", "location"} & {c.name for c in table.columns}


def test_req_nfr_22_every_dependency_listed():
    text = (ROOT / "THIRD_PARTY.md").read_text(encoding="utf-8")
    deps = re.findall(r'^\s+"([a-zA-Z0-9_-]+)', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.M)
    assert deps and all(f"| {d} |" in text for d in deps), [d for d in deps if f"| {d} |" not in text]
    assert (ROOT / "LICENSE").read_text(encoding="utf-8").startswith("MIT License")


def test_req_nfr_31_traceability_matrix_matches_specs():
    spec = importlib.util.spec_from_file_location("ct", ROOT / "scripts/check_traceability.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    assert set(module.requirements()) == {
        line.split("|")[1].strip()
        for line in (ROOT / "docs/traceability.md").read_text(encoding="utf-8").splitlines()
        if line.startswith("| REQ-")
    }
