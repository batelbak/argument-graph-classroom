from datetime import datetime

from sqlalchemy import delete, insert, select, update
from sqlalchemy.engine import Connection

from app.db import sessions


def create(conn: Connection, token_hash: str, user_id: int, now: datetime) -> None:
    conn.execute(
        insert(sessions).values(token_hash=token_hash, user_id=user_id, created_at=now, last_seen_at=now)
    )


def get(conn: Connection, token_hash: str):  # type: ignore[no-untyped-def]
    return conn.execute(select(sessions).where(sessions.c.token_hash == token_hash)).first()


def touch(conn: Connection, token_hash: str, now: datetime) -> None:
    conn.execute(update(sessions).where(sessions.c.token_hash == token_hash).values(last_seen_at=now))


def remove(conn: Connection, token_hash: str) -> None:
    conn.execute(delete(sessions).where(sessions.c.token_hash == token_hash))
