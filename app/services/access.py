"""Membership check used by every debate-scoped service method (system-design.md 1.3)."""

from dataclasses import dataclass

from sqlalchemy.engine import Connection

from app.repositories import debates as debate_repo
from app.repositories.users import User
from app.services.errors import not_found


@dataclass(frozen=True)
class DebateAccess:
    debate: object  # debates row
    role: str  # OWNER, PRO or CON

    @property
    def is_owner(self) -> bool:
        return self.role == "OWNER"

    @property
    def is_open(self) -> bool:
        return self.debate.status == "OPEN"  # type: ignore[attr-defined]


def load_for_member(conn: Connection, user: User, debate_id: int) -> DebateAccess:
    """NOT_FOUND when the debate is missing or the user is not a member (REQ-DEB-16, A-5)."""
    debate = debate_repo.get(conn, debate_id)
    if debate is None:
        raise not_found()
    if debate.owner_id == user.id:
        return DebateAccess(debate, "OWNER")
    side = debate_repo.membership_side(conn, debate_id, user.id)
    if side is None:
        raise not_found()
    return DebateAccess(debate, side)
