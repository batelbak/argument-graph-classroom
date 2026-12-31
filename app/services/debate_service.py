"""Debate lifecycle (auth-and-debates/design.md 4.3, 4.4)."""

from app.db import Database
from app.repositories import debates as debate_repo
from app.repositories import nodes as node_repo
from app.repositories import results as result_repo
from app.repositories import users as user_repo
from app.repositories.users import User
from app.services.access import load_for_member
from app.services.clock import Clock
from app.services.errors import AppError, debate_closed, forbidden
from app.services.result_service import ResultService


class DebateService:
    def __init__(self, db: Database, clock: Clock, results: ResultService) -> None:
        self.db, self.clock, self.results = db, clock, results

    def create(self, user: User, title: str, claim: str) -> dict:
        if user.role != "FACILITATOR":
            raise forbidden("Only facilitators can create debates.")  # REQ-DEB-13
        with self.db.write() as conn:
            debate_id, claim_id = debate_repo.create(
                conn, title.strip(), user.id, claim.strip(), self.clock.now()
            )
        return {
            "id": debate_id,
            "title": title.strip(),
            "status": "OPEN",
            "claim": {"id": claim_id, "text": claim.strip()},
        }

    def list_for(self, user: User, status: str | None) -> list[dict]:
        with self.db.read() as conn:
            rows = debate_repo.list_for(conn, user.id, status)
        return [
            {
                "id": r.id,
                "title": r.title,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
                "my_role": "OWNER" if r.owner_id == user.id else r.side,
            }
            for r in rows
        ]

    def assign(self, user: User, debate_id: int, email: str, side: str) -> dict:
        with self.db.write() as conn:
            access = load_for_member(conn, user, debate_id)
            if not access.is_owner:
                raise forbidden("Only the facilitator of this debate can assign participants.")  # REQ-DEB-15
            if not access.is_open:
                raise debate_closed()
            found = user_repo.by_email(conn, email.strip().lower())
            if found is None or found[0].role != "PARTICIPANT":
                raise AppError(
                    "USER_NOT_FOUND", 404, "No registered participant has this email."
                )  # REQ-DEB-4
            participant = found[0]
            if debate_repo.membership_side(conn, debate_id, participant.id):
                raise AppError("ALREADY_MEMBER", 409, "This participant is already in a team.")  # REQ-DEB-14
            debate_repo.add_member(conn, debate_id, participant.id, side)
        return {"user_id": participant.id, "display_name": participant.display_name, "side": side}

    def close(self, user: User, debate_id: int) -> dict:
        """One transaction: calculate, store, set CLOSED (REQ-DEB-7). Any error rolls back (REQ-DEB-9)."""
        with self.db.write() as conn:
            access = load_for_member(conn, user, debate_id)
            if not access.is_owner:
                raise forbidden("Only the facilitator of this debate can close it.")
            if not access.is_open:
                raise debate_closed()
            now = self.clock.now()
            outcome, rows = self.results.build_snapshot(node_repo.all_for(conn, debate_id))
            result_repo.store(
                conn, debate_id, outcome.winner, outcome.claim_strength, self.results.version, now, rows
            )
            debate_repo.close(conn, debate_id, now)
        return self.results.get_result(user, debate_id)
