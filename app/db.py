"""Database schema and transactions (system-design.md sections 2 and 5)."""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    PrimaryKeyConstraint,
    String,
    Table,
    Text,
    create_engine,
    event,
    text,
)
from sqlalchemy.engine import Connection, Engine

metadata = MetaData()

users = Table(
    "users",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("display_name", String(50), nullable=False),
    Column("email", String(254), nullable=False, unique=True),
    Column("password_hash", String(255), nullable=False),
    Column("role", String(12), nullable=False),
    Column("created_at", DateTime, nullable=False),
    CheckConstraint("role IN ('FACILITATOR','PARTICIPANT')", name="ck_users_role"),
)

sessions = Table(
    "sessions",
    metadata,
    Column("token_hash", String(64), primary_key=True),
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("created_at", DateTime, nullable=False),
    Column("last_seen_at", DateTime, nullable=False),
)

debates = Table(
    "debates",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("title", String(100), nullable=False),
    Column("owner_id", Integer, ForeignKey("users.id"), nullable=False),
    Column("status", String(6), nullable=False),
    Column("created_at", DateTime, nullable=False),
    Column("closed_at", DateTime),
    CheckConstraint("status IN ('OPEN','CLOSED')", name="ck_debates_status"),
)

memberships = Table(
    "memberships",
    metadata,
    Column("debate_id", Integer, ForeignKey("debates.id", ondelete="CASCADE"), nullable=False),
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("side", String(3), nullable=False),
    PrimaryKeyConstraint("debate_id", "user_id"),
    CheckConstraint("side IN ('PRO','CON')", name="ck_memberships_side"),
)

nodes = Table(
    "nodes",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("debate_id", Integer, ForeignKey("debates.id", ondelete="CASCADE"), nullable=False),
    Column("kind", String(8), nullable=False),
    Column("text", Text, nullable=False),
    Column("base_weight", Float, nullable=False),
    Column("author_id", Integer, ForeignKey("users.id")),
    Column("side", String(3)),
    Column("target_id", Integer, ForeignKey("nodes.id", ondelete="RESTRICT")),
    Column("relation", String(7)),
    Column("created_at", DateTime, nullable=False),
    Column("updated_at", DateTime, nullable=False),
    CheckConstraint("kind IN ('CLAIM','ARGUMENT')", name="ck_nodes_kind"),
    CheckConstraint("base_weight BETWEEN 0 AND 1", name="ck_nodes_weight"),
    CheckConstraint(
        "(kind = 'CLAIM' AND author_id IS NULL AND side IS NULL AND target_id IS NULL"
        " AND relation IS NULL AND base_weight = 0.5)"
        " OR (kind = 'ARGUMENT' AND author_id IS NOT NULL AND side IN ('PRO','CON')"
        " AND target_id IS NOT NULL AND relation IN ('SUPPORT','ATTACK'))",
        name="ck_nodes_shape",
    ),
    Index("ux_nodes_one_claim", "debate_id", unique=True, sqlite_where=text("kind = 'CLAIM'")),
    Index("ix_nodes_target", "target_id"),
)

results = Table(
    "results",
    metadata,
    Column("debate_id", Integer, ForeignKey("debates.id", ondelete="CASCADE"), primary_key=True),
    Column("winner", String(3), nullable=False),
    Column("claim_strength", Float, nullable=False),
    Column("engine_version", String(20), nullable=False),
    Column("computed_at", DateTime, nullable=False),
    CheckConstraint("winner IN ('PRO','CON','TIE')", name="ck_results_winner"),
)

result_nodes = Table(
    "result_nodes",
    metadata,
    Column("debate_id", Integer, ForeignKey("results.debate_id", ondelete="CASCADE"), nullable=False),
    Column("node_id", Integer, ForeignKey("nodes.id"), nullable=False),
    Column("base_weight", Float, nullable=False),
    Column("strength", Float, nullable=False),
    Column("impact", Float),
    PrimaryKeyConstraint("debate_id", "node_id"),
)


def make_engine(url: str) -> Engine:
    engine = create_engine(url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _connect(dbapi_connection, _record) -> None:  # type: ignore[no-untyped-def]
        dbapi_connection.isolation_level = None  # let SQLAlchemy emit BEGIN itself
        cur = dbapi_connection.cursor()
        cur.execute("PRAGMA foreign_keys = ON")
        cur.execute("PRAGMA busy_timeout = 5000")
        cur.close()

    @event.listens_for(engine, "begin")
    def _begin(conn: Connection) -> None:
        # Write transactions take the write lock at the start (section 5, D-6).
        immediate = conn.get_execution_options().get("sqlite_immediate", False)
        conn.exec_driver_sql("BEGIN IMMEDIATE" if immediate else "BEGIN")

    return engine


class Database:
    def __init__(self, url: str) -> None:
        self.engine = make_engine(url)
        self._writer = self.engine.execution_options(sqlite_immediate=True)

    @contextmanager
    def write(self) -> Iterator[Connection]:
        with self._writer.begin() as conn:
            yield conn

    @contextmanager
    def read(self) -> Iterator[Connection]:
        with self.engine.begin() as conn:
            yield conn

    def create_all(self) -> None:
        metadata.create_all(self.engine)
