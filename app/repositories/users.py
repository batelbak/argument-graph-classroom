from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import insert, select
from sqlalchemy.engine import Connection

from app.db import users


@dataclass(frozen=True)
class User:
    id: int
    display_name: str
    email: str
    role: str  # FACILITATOR or PARTICIPANT


def _user(row) -> User:  # type: ignore[no-untyped-def]
    return User(row.id, row.display_name, row.email, row.role)


def by_email(conn: Connection, email: str) -> tuple[User, str] | None:
    row = conn.execute(select(users).where(users.c.email == email)).first()
    return (_user(row), row.password_hash) if row else None


def by_id(conn: Connection, user_id: int) -> User | None:
    row = conn.execute(select(users).where(users.c.id == user_id)).first()
    return _user(row) if row else None


def create(conn: Connection, name: str, email: str, password_hash: str, role: str, now: datetime) -> User:
    new_id = conn.execute(
        insert(users).values(
            display_name=name, email=email, password_hash=password_hash, role=role, created_at=now
        )
    ).inserted_primary_key[0]
    return User(new_id, name, email, role)
