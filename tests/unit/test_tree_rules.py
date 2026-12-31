"""Tree validation and the BR-20 side rule."""

import itertools

import pytest

from app.domain.model import NodeKind, Relation, Side, TreeNode
from app.domain.rules import allowed_relation
from app.domain.tree import validate_tree

C, ARG = NodeKind.CLAIM, NodeKind.ARGUMENT
ALLOWED = {
    (Side.PRO, C, None): Relation.SUPPORT,
    (Side.PRO, ARG, Side.PRO): Relation.SUPPORT,
    (Side.PRO, ARG, Side.CON): Relation.ATTACK,
    (Side.CON, C, None): Relation.ATTACK,
    (Side.CON, ARG, Side.CON): Relation.SUPPORT,
    (Side.CON, ARG, Side.PRO): Relation.ATTACK,
}


@pytest.mark.parametrize("key,relation", list(itertools.product(ALLOWED, list(Relation))))
def test_req_arg_4_all_twelve_combinations(key, relation):  # type: ignore[no-untyped-def]
    assert allowed_relation(*key, relation) == (relation == ALLOWED[key])


def test_req_arg_6_valid_tree():
    assert validate_tree([TreeNode(1, C, None), TreeNode(2, ARG, 1), TreeNode(3, ARG, 2)]).ok


@pytest.mark.parametrize(
    "nodes,reason",
    [
        ([TreeNode(1, C, None), TreeNode(2, ARG, 2)], "SELF_REFERENCE"),
        ([TreeNode(1, C, None), TreeNode(2, ARG, 3), TreeNode(3, ARG, 2)], "CYCLE"),
        ([TreeNode(1, C, None), TreeNode(2, ARG, 9)], "ORPHAN"),
        ([TreeNode(1, C, None), TreeNode(2, C, None)], "ROOT_INVALID"),
    ],
)
def test_req_arg_18_invalid_trees(nodes, reason):  # type: ignore[no-untyped-def]
    check = validate_tree(nodes)
    assert not check.ok and check.reason == reason
