from datetime import datetime

from sqlalchemy import func, insert, or_, select, update
from sqlalchemy.engine import Connection

from app.db import debates, memberships, nodes, users


def create(conn: Connection, title: str, owner_id: int, claim: str, now: datetime) -> tuple[int, int]:
    debate_id = conn.execute(
        insert(debates).values(title=title, owner_id=owner_id, status="OPEN", created_at=now)
    ).inserted_primary_key[0]
    claim_id = conn.execute(
        insert(nodes).values(
            debate_id=debate_id, kind="CLAIM", text=claim, base_weight=0.5, created_at=now, updated_at=now
        )
    ).inserted_primary_key[0]
    return debate_id, claim_id


def get(conn: Connection, debate_id: int):  # type: ignore[no-untyped-def]
    return conn.execute(select(debates).where(debates.c.id == debate_id)).first()


def membership_side(conn: Connection, debate_id: int, user_id: int) -> str | None:
    return conn.execute(
        select(memberships.c.side).where(
            memberships.c.debate_id == debate_id, memberships.c.user_id == user_id
        )
    ).scalar()


def add_member(conn: Connection, debate_id: int, user_id: int, side: str) -> None:
    conn.execute(insert(memberships).values(debate_id=debate_id, user_id=user_id, side=side))


def members(conn: Connection, debate_id: int) -> list:
    return list(
        conn.execute(
            select(users.c.id, users.c.display_name, memberships.c.side)
            .join(memberships, memberships.c.user_id == users.c.id)
            .where(memberships.c.debate_id == debate_id)
            .order_by(memberships.c.side, users.c.display_name)
        )
    )


def list_for(conn: Connection, user_id: int, status: str | None) -> list:
    member_of = select(memberships.c.debate_id).where(memberships.c.user_id == user_id)
    q = (
        select(debates, memberships.c.side)
        .outerjoin(
            memberships, (memberships.c.debate_id == debates.c.id) & (memberships.c.user_id == user_id)
        )
        .where(or_(debates.c.owner_id == user_id, debates.c.id.in_(member_of)))
    )
    if status:
        q = q.where(debates.c.status == status)
    return list(conn.execute(q.order_by(debates.c.created_at.desc(), debates.c.id.desc())))


def close(conn: Connection, debate_id: int, now: datetime) -> None:
    conn.execute(update(debates).where(debates.c.id == debate_id).values(status="CLOSED", closed_at=now))


def count_arguments(conn: Connection, debate_id: int) -> int:
    return conn.execute(
        select(func.count())
        .select_from(nodes)
        .where(nodes.c.debate_id == debate_id, nodes.c.kind == "ARGUMENT")
    ).scalar_one()
