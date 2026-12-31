"""Domain enums and value types (argument-graph/design.md section 3)."""

from dataclasses import dataclass
from enum import StrEnum


class Side(StrEnum):
    PRO = "PRO"
    CON = "CON"


class Relation(StrEnum):
    SUPPORT = "SUPPORT"
    ATTACK = "ATTACK"


class NodeKind(StrEnum):
    CLAIM = "CLAIM"
    ARGUMENT = "ARGUMENT"


class Winner(StrEnum):
    PRO = "PRO"
    CON = "CON"
    TIE = "TIE"


@dataclass(frozen=True)
class TreeNode:
    id: int
    kind: NodeKind
    target_id: int | None
