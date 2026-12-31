"""Base weights (REQ-ARG-11 to 13, 19, 20)."""

from app.db import Database
from app.repositories import nodes as node_repo
from app.repositories.users import User
from app.services.access import load_for_member
from app.services.clock import Clock
from app.services.errors import AppError, debate_closed, forbidden, not_found


class WeightService:
    def __init__(self, db: Database, clock: Clock) -> None:
        self.db, self.clock = db, clock

    def set_weight(self, user: User, debate_id: int, node_id: int, weight: float) -> dict:
        with self.db.write() as conn:
            access = load_for_member(conn, user, debate_id)
            node = node_repo.get(conn, debate_id, node_id)
            if node is None:
                raise not_found()
            if not access.is_owner:
                raise forbidden("Only the facilitator sets weights.")  # REQ-ARG-19
            if not access.is_open:
                raise debate_closed()
            if node.kind == "CLAIM":
                raise AppError(
                    "CLAIM_WEIGHT_FIXED", 422, "The central claim always has weight 0.5."
                )  # REQ-ARG-20
            node_repo.set_weight(conn, node_id, weight, self.clock.now())
        return {"node_id": node_id, "base_weight": weight}
