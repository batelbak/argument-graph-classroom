"""Tree validation (BR-7, REQ-ARG-6, REQ-ARG-18)."""

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.model import NodeKind, TreeNode


@dataclass(frozen=True)
class TreeCheck:
    ok: bool
    reason: str | None = None
    node_id: int | None = None


def validate_tree(nodes: Sequence[TreeNode]) -> TreeCheck:
    """Return ok when there is exactly one claim and every argument reaches it without a cycle."""
    claims = [n for n in nodes if n.kind is NodeKind.CLAIM]
    if len(claims) != 1 or claims[0].target_id is not None:
        return TreeCheck(False, "ROOT_INVALID")
    by_id = {n.id: n for n in nodes}
    if len(by_id) != len(nodes):
        return TreeCheck(False, "DUPLICATE_ID")
    reaches = {claims[0].id}
    for start in nodes:
        path: list[int] = []
        on_path: set[int] = set()
        node = start
        while node.id not in reaches:
            if node.target_id == node.id:
                return TreeCheck(False, "SELF_REFERENCE", node.id)
            if node.id in on_path:
                return TreeCheck(False, "CYCLE", start.id)
            if node.target_id not in by_id:
                return TreeCheck(False, "ORPHAN", node.id)
            on_path.add(node.id)
            path.append(node.id)
            node = by_id[node.target_id]
        reaches.update(path)
    return TreeCheck(True)
