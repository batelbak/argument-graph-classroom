"""Allowed relations between sides (BR-20, REQ-ARG-4)."""

from app.domain.model import NodeKind, Relation, Side


def implied_relation(author_side: Side, target_kind: NodeKind, target_side: Side | None) -> Relation:
    """The single relation BR-20 allows for this author and target."""
    if target_kind is NodeKind.CLAIM:
        return Relation.SUPPORT if author_side is Side.PRO else Relation.ATTACK
    return Relation.SUPPORT if author_side == target_side else Relation.ATTACK


def allowed_relation(
    author_side: Side, target_kind: NodeKind, target_side: Side | None, relation: Relation
) -> bool:
    return relation == implied_relation(author_side, target_kind, target_side)
