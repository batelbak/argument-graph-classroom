"""Arguments (argument-graph/design.md section 4). Checks follow the precedence order of tech.md."""

from app.db import Database
from app.domain.model import NodeKind, Relation, Side, TreeNode
from app.domain.rules import allowed_relation
from app.domain.tree import validate_tree
from app.repositories import debates as debate_repo
from app.repositories import nodes as node_repo
from app.repositories.users import User
from app.services.access import load_for_member
from app.services.clock import Clock
from app.services.errors import AppError, debate_closed, forbidden, not_found

MAX_ARGUMENTS = 200  # A-14


def _tree(rows: list) -> list[TreeNode]:
    return [TreeNode(r.id, NodeKind(r.kind), r.target_id) for r in rows]


def _view(row, author_name: str) -> dict:  # type: ignore[no-untyped-def]
    return {
        "id": row.id,
        "text": row.text,
        "side": row.side,
        "target_id": row.target_id,
        "relation": row.relation,
        "author": {"id": row.author_id, "display_name": author_name},
    }


class ArgumentService:
    def __init__(self, db: Database, clock: Clock) -> None:
        self.db, self.clock = db, clock

    def add(self, user: User, debate_id: int, text: str, target_id: int, relation: str) -> dict:
        with self.db.write() as conn:
            access = load_for_member(conn, user, debate_id)
            if access.is_owner:
                raise forbidden("The facilitator does not add arguments.")  # A-6, REQ-ARG-5
            if not access.is_open:
                raise debate_closed()
            target = node_repo.get(conn, debate_id, target_id)
            if target is None:
                raise AppError("TARGET_NOT_FOUND", 404, "The target is not part of this debate.")  # REQ-ARG-3
            target_side = Side(target.side) if target.side else None
            if not allowed_relation(
                Side(access.role), NodeKind(target.kind), target_side, Relation(relation)
            ):
                raise AppError(
                    "RELATION_NOT_ALLOWED", 422, "Your side cannot use this relation here."
                )  # BR-20
            rows = node_repo.all_for(conn, debate_id)
            new_id = max(r.id for r in rows) + 1
            if not validate_tree([*_tree(rows), TreeNode(new_id, NodeKind.ARGUMENT, target_id)]).ok:
                raise AppError("GRAPH_INVALID", 409, "This would break the argument tree.")  # REQ-ARG-18
            if debate_repo.count_arguments(conn, debate_id) >= MAX_ARGUMENTS:
                raise AppError("LIMIT_REACHED", 409, "This debate already has 200 arguments.")  # REQ-ARG-22
            arg_id = node_repo.add_argument(
                conn, debate_id, user.id, access.role, target_id, relation, text.strip(), self.clock.now()
            )
            return _view(node_repo.get(conn, debate_id, arg_id), user.display_name)

    def _own_argument(self, conn, user: User, debate_id: int, argument_id: int):  # type: ignore[no-untyped-def]
        access = load_for_member(conn, user, debate_id)
        arg = node_repo.get(conn, debate_id, argument_id)
        if arg is None or arg.kind != "ARGUMENT":
            raise not_found()
        if arg.author_id != user.id:
            raise forbidden("Only the author can change this argument.")  # REQ-ARG-8
        if not access.is_open:
            raise debate_closed()
        return arg

    def edit(self, user: User, debate_id: int, argument_id: int, text: str) -> dict:
        with self.db.write() as conn:
            self._own_argument(conn, user, debate_id, argument_id)
            node_repo.set_text(conn, argument_id, text.strip(), self.clock.now())  # text only (A-7)
            return _view(node_repo.get(conn, debate_id, argument_id), user.display_name)

    def delete(self, user: User, debate_id: int, argument_id: int) -> None:
        with self.db.write() as conn:
            self._own_argument(conn, user, debate_id, argument_id)
            if node_repo.child_count(conn, argument_id):
                raise AppError("HAS_CHILDREN", 409, "Other arguments answer this one.")  # REQ-ARG-10
            node_repo.remove(conn, argument_id)
            if not validate_tree(_tree(node_repo.all_for(conn, debate_id))).ok:
                raise AppError("GRAPH_INVALID", 409, "This would break the argument tree.")
