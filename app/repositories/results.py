from datetime import datetime

from sqlalchemy import insert, select
from sqlalchemy.engine import Connection

from app.db import result_nodes, results


def store(
    conn: Connection,
    debate_id: int,
    winner: str,
    claim_strength: float,
    version: str,
    now: datetime,
    rows: list[dict],
) -> None:
    conn.execute(
        insert(results).values(
            debate_id=debate_id,
            winner=winner,
            claim_strength=claim_strength,
            engine_version=version,
            computed_at=now,
        )
    )
    conn.execute(insert(result_nodes), [{"debate_id": debate_id, **r} for r in rows])


def get(conn: Connection, debate_id: int):  # type: ignore[no-untyped-def]
    head = conn.execute(select(results).where(results.c.debate_id == debate_id)).first()
    if head is None:
        return None, []
    rows = list(conn.execute(select(result_nodes).where(result_nodes.c.debate_id == debate_id)))
    return head, rows
