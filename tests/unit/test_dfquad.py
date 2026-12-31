"""DF-QuAD engine. Expected values are the hand-computed examples of dfquad-result/requirements.md."""

import ast
import random
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from app.domain.dfquad import EngineInputError, EngineNode, aggregate, combine, compute, decide_winner
from app.domain.model import Relation, Winner

TOL = 1e-9
A, S = Relation.ATTACK, Relation.SUPPORT
unit = st.floats(min_value=0, max_value=1, allow_nan=False)


@pytest.mark.parametrize(
    "values,expected", [([], 0.0), ([0.5], 0.5), ([0.5, 0.5], 0.75), ([0.2, 0.5, 0.5], 0.8)]
)
def test_req_calc_1_aggregate_examples(values, expected):  # type: ignore[no-untyped-def]
    assert abs(aggregate(values) - expected) <= TOL


@given(st.lists(unit, max_size=8))
def test_req_calc_1_aggregate_bounds_and_order(values):  # type: ignore[no-untyped-def]
    result = aggregate(values)
    assert -TOL <= result <= 1 + TOL
    assert abs(aggregate(list(reversed(values))) - result) <= TOL


@pytest.mark.parametrize(
    "v0,att,sup,expected",
    [
        (0.5, [], [], 0.5),
        (0.5, [0.5], [], 0.25),
        (0.5, [], [0.5], 0.75),
        (0.8, [0.6], [0.6], 0.8),
        (0.5, [0.5, 0.5], [0.5], 0.375),
        (0.4, [0.2], [0.5, 0.5], 0.73),
    ],
)
def test_req_calc_2_combine_examples(v0, att, sup, expected):  # type: ignore[no-untyped-def]
    assert abs(combine(v0, aggregate(att), aggregate(sup)) - expected) <= TOL


@given(unit, unit, unit, unit)
def test_req_calc_2_attacker_never_raises_supporter_never_lowers(v0, va, vs, extra):  # type: ignore[no-untyped-def]
    base = combine(v0, va, vs)
    assert 0 - TOL <= base <= 1 + TOL
    assert combine(v0, aggregate([va, extra]), vs) <= base + TOL
    assert combine(v0, va, aggregate([vs, extra])) >= base - TOL


def _chain() -> list[EngineNode]:
    return [EngineNode(1, 0.5, None, None), EngineNode(2, 0.6, 1, S), EngineNode(3, 0.8, 2, A)]


def test_req_calc_3_chain_example():
    r = compute(_chain())
    s = {n.id: n.strength for n in r.nodes}
    assert abs(s[3] - 0.8) <= TOL and abs(s[2] - 0.12) <= TOL and abs(r.claim_strength - 0.56) <= TOL
    assert r.winner == Winner.PRO


def test_req_calc_3_deep_chain_no_recursion_error():
    nodes = [EngineNode(1, 0.5, None, None)] + [EngineNode(i, 0.5, i - 1, S) for i in range(2, 1002)]
    assert 0 <= compute(nodes).claim_strength <= 1


@pytest.mark.parametrize(
    "strength,winner", [(0.51, "PRO"), (0.49, "CON"), (0.5, "TIE"), (0.5000000005, "TIE")]
)
def test_req_calc_4_winner(strength, winner):  # type: ignore[no-untyped-def]
    assert decide_winner(strength) == winner


def test_req_calc_5_empty_debate_is_tie():
    r = compute([EngineNode(1, 0.5, None, None)])
    assert r.claim_strength == 0.5 and r.winner == Winner.TIE


def test_req_calc_6_order_independent_identical_values():
    nodes = _chain() + [EngineNode(4, 0.3, 1, S), EngineNode(5, 0.7, 1, A), EngineNode(6, 0.45, 5, A)]
    reference = {n.id: n.strength for n in compute(nodes).nodes}
    rng = random.Random(1)
    for _ in range(100):
        shuffled = nodes[:]
        rng.shuffle(shuffled)
        assert {n.id: n.strength for n in compute(shuffled).nodes} == reference


def test_req_calc_6_domain_imports_no_io():
    banned = {
        "sqlalchemy",
        "fastapi",
        "starlette",
        "sqlite3",
        "os",
        "io",
        "time",
        "random",
        "datetime",
        "socket",
        "httpx",
        "app.services",
        "app.repositories",
        "app.web",
    }
    for path in Path("app/domain").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = (
                [a.name for a in node.names]
                if isinstance(node, ast.Import)
                else ([node.module or ""] if isinstance(node, ast.ImportFrom) else [])
            )
            for name in names:
                assert not any(name == b or name.startswith(b + ".") for b in banned), (path, name)


def test_req_calc_11_impacts_chain():
    impact = {n.id: n.impact for n in compute(_chain()).nodes}
    assert impact[1] is None
    assert abs(impact[2] - 0.06) <= TOL and abs(impact[3] + 0.48) <= TOL


def test_req_arg_18_engine_rejects_invalid_tree():
    with pytest.raises(EngineInputError):
        compute([EngineNode(1, 0.5, None, None), EngineNode(2, 0.5, 3, S), EngineNode(3, 0.5, 2, A)])
