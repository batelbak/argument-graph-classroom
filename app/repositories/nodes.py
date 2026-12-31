from datetime import datetime

from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.engine import Connection

from app.db import nodes, users


def all_for(conn: Connection, debate_id: int) -> list:
    """Every node of a debate with the author's display name, in id order."""
    return list(
        conn.execute(
            select(nodes, users.c.display_name.label("author_name"))
            .outerjoin(users, users.c.id == nodes.c.author_id)
            .where(nodes.c.debate_id == debate_id)
            .order_by(nodes.c.id)
        )
    )


def get(conn: Connection, debate_id: int, node_id: int):  # type: ignore[no-untyped-def]
    return conn.execute(select(nodes).where(nodes.c.id == node_id, nodes.c.debate_id == debate_id)).first()


def add_argument(
    conn: Connection,
    debate_id: int,
    author_id: int,
    side: str,
    target_id: int,
    relation: str,
    text: str,
    now: datetime,
) -> int:
    return conn.execute(
        insert(nodes).values(
            debate_id=debate_id,
            kind="ARGUMENT",
            text=text,
            base_weight=0.5,
            author_id=author_id,
            side=side,
            target_id=target_id,
            relation=relation,
            created_at=now,
            updated_at=now,
        )
    ).inserted_primary_key[0]


def set_text(conn: Connection, node_id: int, text: str, now: datetime) -> None:
    conn.execute(update(nodes).where(nodes.c.id == node_id).values(text=text, updated_at=now))


def set_weight(conn: Connection, node_id: int, weight: float, now: datetime) -> None:
    conn.execute(update(nodes).where(nodes.c.id == node_id).values(base_weight=weight, updated_at=now))


def child_count(conn: Connection, node_id: int) -> int:
    return conn.execute(
        select(func.count()).select_from(nodes).where(nodes.c.target_id == node_id)
    ).scalar_one()


def remove(conn: Connection, node_id: int) -> None:
    conn.execute(delete(nodes).where(nodes.c.id == node_id))
