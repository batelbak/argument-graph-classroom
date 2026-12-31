"""Debate view with weights filtered by role and status (REQ-ARG-14, 15, 21)."""

from app.db import Database
from app.repositories import debates as debate_repo
from app.repositories import nodes as node_repo
from app.repositories.users import User
from app.services.access import load_for_member


class GraphQuery:
    def __init__(self, db: Database) -> None:
        self.db = db

    def debate_view(self, user: User, debate_id: int) -> dict:
        with self.db.read() as conn:
            access = load_for_member(conn, user, debate_id)
            rows = node_repo.all_for(conn, debate_id)
            members = debate_repo.members(conn, debate_id)
        d = access.debate
        weights_visible = access.is_owner or not access.is_open
        claim = next(r for r in rows if r.kind == "CLAIM")
        arguments = []
        for r in rows:
            if r.kind != "ARGUMENT":
                continue
            item = {
                "id": r.id,
                "text": r.text,
                "author": {"id": r.author_id, "display_name": r.author_name},
                "side": r.side,
                "target_id": r.target_id,
                "relation": r.relation,
                "created_at": r.created_at.isoformat(),
            }
            if weights_visible:
                item["base_weight"] = r.base_weight  # key left out otherwise (REQ-ARG-14)
            arguments.append(item)
        return {
            "id": d.id,
            "title": d.title,
            "status": d.status,
            "my_role": access.role,
            "weights_visible": weights_visible,
            "claim": {"id": claim.id, "text": claim.text},
            "arguments": arguments,
            "members": [{"id": m.id, "display_name": m.display_name, "side": m.side} for m in members],
        }
