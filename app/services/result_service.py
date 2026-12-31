"""Result: preview, stored snapshot, explanation (dfquad-result/design.md section 4)."""

from app.db import Database
from app.domain.dfquad import ENGINE_VERSION, TOLERANCE, EngineNode, EngineResult, compute
from app.domain.model import Relation
from app.repositories import nodes as node_repo
from app.repositories import results as result_repo
from app.repositories.users import User
from app.services.access import load_for_member
from app.services.errors import AppError

CITATION = (
    "Rago, Toni, Aurisicchio, Baroni. Discontinuity-Free Decision Support with "
    "Quantitative Argumentation Debates. KR 2016."
)


def _engine_nodes(rows: list) -> list[EngineNode]:
    return [
        EngineNode(r.id, r.base_weight, r.target_id, Relation(r.relation) if r.relation else None)
        for r in rows
    ]


class ResultService:
    version = ENGINE_VERSION

    def __init__(self, db: Database) -> None:
        self.db = db

    def build_snapshot(self, rows: list) -> tuple[EngineResult, list[dict]]:
        outcome = compute(_engine_nodes(rows))
        stored = [
            {"node_id": n.id, "base_weight": n.base_weight, "strength": n.strength, "impact": n.impact}
            for n in outcome.nodes
        ]
        return outcome, stored

    def get_result(self, user: User, debate_id: int) -> dict:
        with self.db.read() as conn:
            access = load_for_member(conn, user, debate_id)
            rows = node_repo.all_for(conn, debate_id)
            if not access.is_open:
                head, stored = result_repo.get(
                    conn, debate_id
                )  # stored values, never recalculated (REQ-CALC-14)
                values = {s.node_id: (s.base_weight, s.strength, s.impact) for s in stored}
                winner, claim_strength, preview = head.winner, head.claim_strength, False
            elif access.is_owner:
                outcome = compute(_engine_nodes(rows))  # preview, not stored (REQ-CALC-7)
                values = {n.id: (n.base_weight, n.strength, n.impact) for n in outcome.nodes}
                winner, claim_strength, preview = str(outcome.winner), outcome.claim_strength, True
            else:
                raise AppError("RESULT_NOT_PUBLISHED", 403, "The result is published when the debate closes.")
        children: dict[int, list[int]] = {r.id: [] for r in rows}
        for r in rows:
            if r.target_id is not None:
                children[r.target_id].append(r.id)
        nodes = []
        for r in rows:
            w, s, i = values[r.id]
            item = {
                "id": r.id,
                "kind": r.kind,
                "text": r.text,
                "base_weight": w,
                "strength": s,
                "impact": i,
                "children": children[r.id],
            }
            if r.kind == "ARGUMENT":
                item.update(
                    side=r.side,
                    relation=r.relation,
                    target_id=r.target_id,
                    author={"id": r.author_id, "display_name": r.author_name},
                )
            nodes.append(item)
        result = {
            "debate_id": debate_id,
            "preview": preview,
            "winner": winner,
            "claim_strength": claim_strength,
            "method": "DF-QuAD",
            "citation": CITATION,
            "nodes": nodes,
        }
        if not preview and not access.is_owner:
            by_id = {n["id"]: n for n in nodes}
            feedback = []
            for n in nodes:
                if n["kind"] != "ARGUMENT" or n["author"]["id"] != user.id:
                    continue
                diff = n["strength"] - n["base_weight"]
                status = (
                    "STRENGTHENED" if diff > TOLERANCE else "WEAKENED" if diff < -TOLERANCE else "UNCHANGED"
                )
                attackers = [
                    {"id": c, "text": by_id[c]["text"], "strength": by_id[c]["strength"]}
                    for c in n["children"]
                    if by_id[c]["relation"] == "ATTACK"
                ]
                feedback.append({"argument_id": n["id"], "status": status, "attackers": attackers})
            result["my_feedback"] = feedback  # REQ-CALC-12
        return result
