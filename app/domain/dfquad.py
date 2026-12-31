"""DF-QuAD engine (BR-12 to BR-17, dfquad-result/design.md section 3).

Pure function of its input: no clock, randomness, user or I/O (BR-17).
Source: Rago, Toni, Aurisicchio, Baroni. Discontinuity-Free Decision Support with
Quantitative Argumentation Debates. KR 2016.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.model import NodeKind, Relation, TreeNode, Winner
from app.domain.tree import validate_tree

ENGINE_VERSION = "dfquad-1"
TOLERANCE = 1e-9


class EngineInputError(ValueError):
    """The input is not a valid debate tree."""


@dataclass(frozen=True)
class EngineNode:
    id: int
    base_weight: float
    target_id: int | None  # None only for the central claim
    relation: Relation | None  # None only for the central claim


@dataclass(frozen=True)
class NodeOutcome:
    id: int
    base_weight: float
    strength: float
    impact: float | None  # None for the central claim


@dataclass(frozen=True)
class EngineResult:
    claim_id: int
    claim_strength: float
    winner: Winner
    nodes: tuple[NodeOutcome, ...]  # sorted by id


def aggregate(values: Sequence[float]) -> float:
    """BR-12 probabilistic sum, F(empty) = 0, applied in the given order."""
    result = 0.0
    for v in values:
        result = result + v - result * v
    return result


def combine(v0: float, va: float, vs: float) -> float:
    """BR-13."""
    if va >= vs:
        return v0 - v0 * (va - vs)
    return v0 + (1.0 - v0) * (vs - va)


def decide_winner(claim_strength: float) -> Winner:
    """BR-15."""
    if claim_strength > 0.5 + TOLERANCE:
        return Winner.PRO
    if claim_strength < 0.5 - TOLERANCE:
        return Winner.CON
    return Winner.TIE


def _clamp(x: float) -> float:
    return min(1.0, max(0.0, x))


def _strength(node: EngineNode, children: list[EngineNode], strength: dict[int, float]) -> float:
    att = [strength[c.id] for c in children if c.relation is Relation.ATTACK]
    sup = [strength[c.id] for c in children if c.relation is Relation.SUPPORT]
    return _clamp(combine(node.base_weight, aggregate(att), aggregate(sup)))


def compute(nodes: Sequence[EngineNode]) -> EngineResult:
    """Strength of every node bottom-up (BR-14), impact of every argument (REQ-CALC-11), winner (BR-15)."""
    tree = [
        TreeNode(n.id, NodeKind.CLAIM if n.target_id is None else NodeKind.ARGUMENT, n.target_id)
        for n in nodes
    ]
    check = validate_tree(tree)
    if not check.ok:
        raise EngineInputError(f"{check.reason} at node {check.node_id}")

    by_id = {n.id: n for n in nodes}
    claim = next(n for n in nodes if n.target_id is None)
    children: dict[int, list[EngineNode]] = {n.id: [] for n in nodes}
    for n in sorted(nodes, key=lambda n: n.id):  # fixed order: results do not depend on input order (D-8)
        if n.target_id is not None:
            children[n.target_id].append(n)

    order: list[int] = []
    stack = [(claim.id, False)]  # explicit stack: a 1000-deep chain must not hit the recursion limit
    while stack:
        node_id, done = stack.pop()
        if done:
            order.append(node_id)
        else:
            stack.append((node_id, True))
            stack.extend((c.id, False) for c in reversed(children[node_id]))

    strength: dict[int, float] = {}
    for node_id in order:
        strength[node_id] = _strength(by_id[node_id], children[node_id], strength)

    impact: dict[int, float] = {}
    for n in nodes:
        if n.target_id is None:
            continue
        parent = by_id[n.target_id]
        others = [c for c in children[parent.id] if c.id != n.id]
        impact[n.id] = strength[parent.id] - _strength(parent, others, strength)

    outcomes = tuple(
        NodeOutcome(n.id, n.base_weight, strength[n.id], impact.get(n.id))
        for n in sorted(nodes, key=lambda n: n.id)
    )
    return EngineResult(claim.id, strength[claim.id], decide_winner(strength[claim.id]), outcomes)
