"""Commands: seed-demo, wipe-data, backup (system-design.md section 11).

uv run python -m app.cli seed-demo
uv run python -m app.cli wipe-data --yes
uv run python -m app.cli backup backups/debateboard-2027-01-11.db
"""

import argparse
import sqlite3
import sys
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import delete, select

from app.config import get_settings
from app.db import Database, metadata, nodes, users
from app.main import build_services
from app.services.clock import SystemClock

EXTRA_PASSWORD = "change-me-demo"  # synthetic extra participants (README, demonstration steps)

# The rich demo debate: (key, author, target key or None for the claim, relation, weight, text).
PHONES = [
    ("P1", "pro", None, "SUPPORT", 0.8, "הטלפון פוגע בריכוז בשיעורים: התראות קופצות כל כמה דקות"),
    ("C1", "con", "P1", "ATTACK", 0.5, "אפשר להשתמש במצב שקט ובכללי כיתה ברורים במקום איסור מלא"),
    ("P2", "maya", "C1", "ATTACK", 0.6, "מחקרים מראים שגם טלפון שקט שמונח על השולחן מסיח את הדעת"),
    ("P3", "maya", "P1", "SUPPORT", 0.7, "מורים מדווחים על ירידה בהשתתפות כשהטלפונים על השולחן"),
    ("P4", "pro", None, "SUPPORT", 0.6, "הפסקות בלי מסכים מעודדות משחק ושיחה בין תלמידים"),
    ("C2", "yoni", "P4", "ATTACK", 0.4, "תלמידים שומרים על קשר עם חברים גם דרך הטלפון"),
    ("C3", "con", None, "ATTACK", 0.7, "הורים צריכים להשיג את הילדים שלהם במקרה חירום"),
    ("P5", "pro", "C3", "ATTACK", 0.6, "בחירום אפשר להתקשר למזכירות בית הספר"),
    ("C4", "yoni", "P5", "ATTACK", 0.5, "בחירום אמיתי המזכירות עמוסה ולא תמיד זמינה"),
    ("C5", "con", "C3", "SUPPORT", 0.5, "לתלמידים עם צרכים רפואיים הטלפון הוא כלי חיוני"),
    ("C6", "yoni", None, "ATTACK", 0.6, "הטלפון הוא כלי למידה: מילון, מחשבון וחיפוש מידע"),
    ("P6", "maya", "C6", "ATTACK", 0.5, "בית הספר יכול לספק מחשבים וטאבלטים לשיעור"),
    ("C7", "con", "C6", "SUPPORT", 0.4, "שימוש אחראי בטכנולוגיה הוא מיומנות שצריך לתרגל"),
    ("P7", "pro", "C7", "ATTACK", 0.3, "אפשר ללמד שימוש אחראי בשיעורים ייעודיים בלי טלפון כל היום"),
]


class DemoAccounts(BaseSettings):
    """Synthetic demo accounts; the MCP server uses the same variables (mcp-debate-graph design 3.1)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    mcp_owner_email: str = "owner@demo.example"
    mcp_owner_password: str = "change-me-owner"
    mcp_pro_email: str = "pro@demo.example"
    mcp_pro_password: str = "change-me-pro"
    mcp_con_email: str = "con@demo.example"
    mcp_con_password: str = "change-me-con"


def seed_demo(db: Database) -> int:
    settings = get_settings()
    if settings.app_env != "dev":
        print("seed-demo runs only with APP_ENV=dev", file=sys.stderr)
        return 1
    with db.read() as conn:
        if conn.execute(select(users.c.id).limit(1)).first():
            print("the database already has users; run wipe-data --yes first", file=sys.stderr)
            return 1
    acc = DemoAccounts()
    s = build_services(settings, db, SystemClock())
    owner = s.auth.register("נועה (מנחה)", acc.mcp_owner_email, acc.mcp_owner_password, "FACILITATOR")
    people = {
        "pro": (acc.mcp_pro_email, acc.mcp_pro_password, "דניאל"),
        "con": (acc.mcp_con_email, acc.mcp_con_password, "תמר"),
        "maya": ("maya@demo.example", EXTRA_PASSWORD, "מאיה"),
        "yoni": ("yoni@demo.example", EXTRA_PASSWORD, "יוני"),
    }
    for email, password, name in people.values():
        s.auth.register(name, email, password, "PARTICIPANT")
    user = {k: s.auth.login(e, p).user for k, (e, p, _n) in people.items()}
    side = {"pro": "PRO", "maya": "PRO", "con": "CON", "yoni": "CON"}

    # Debate 1: the short chain example of REQ-CALC-3 (claim strength 0.56).
    chain = s.debates.create(owner, "שיעורי בית", "שיעורי בית צריכים להיות רשות")
    for k in ("pro", "con"):
        s.debates.assign(owner, chain["id"], people[k][0], side[k])
    b = s.arguments.add(
        user["pro"], chain["id"], "תלמידים לומדים טוב יותר כשהם בוחרים", chain["claim"]["id"], "SUPPORT"
    )
    lc = s.arguments.add(user["con"], chain["id"], "תלמידים רבים ידלגו על תרגול", b["id"], "ATTACK")
    s.weights.set_weight(owner, chain["id"], b["id"], 0.6)
    s.weights.set_weight(owner, chain["id"], lc["id"], 0.8)

    # Debate 2 (newest, shown first): a fuller debate with 14 arguments on four levels.
    phones = s.debates.create(owner, "טלפונים בבית הספר", "יש לאסור שימוש בטלפונים ניידים בבית הספר")
    for k in people:
        s.debates.assign(owner, phones["id"], people[k][0], side[k])
    ids: dict[str, int] = {}
    for key, author, target, relation, weight, text in PHONES:
        target_id = phones["claim"]["id"] if target is None else ids[target]
        ids[key] = s.arguments.add(user[author], phones["id"], text, target_id, relation)["id"]
        s.weights.set_weight(owner, phones["id"], ids[key], weight)
    preview = s.results.get_result(owner, phones["id"])
    print(
        f"seeded: 5 demo accounts; debate {chain['id']} (chain example, 0.56) and debate {phones['id']}"
        f" ({len(PHONES)} arguments, preview {preview['claim_strength']:.3f}, winner {preview['winner']})"
    )
    return 0


def wipe_data(db: Database) -> int:
    with db.write() as conn:
        for table in reversed(metadata.sorted_tables):
            if table is nodes:
                # target_id is ON DELETE RESTRICT, so delete leaves first, level by level.
                answered = select(nodes.c.target_id).where(nodes.c.target_id.is_not(None))
                while conn.execute(delete(nodes).where(nodes.c.id.not_in(answered))).rowcount:
                    pass
            conn.execute(delete(table))
    print("all data deleted (REQ-NFR-23)")
    return 0


def backup(target: str) -> int:
    url = get_settings().database_url
    if not url.startswith("sqlite:///"):
        print("backup supports SQLite only", file=sys.stderr)
        return 1
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    src = sqlite3.connect(url.removeprefix("sqlite:///"))
    dst = sqlite3.connect(target)
    with dst:
        src.backup(dst)  # SQLite online backup API: safe while the app runs
    src.close()
    dst.close()
    print(f"backup written to {target}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("seed-demo", help="create synthetic demo accounts and two demo debates")
    wipe = sub.add_parser("wipe-data", help="delete all accounts and debates")
    wipe.add_argument("--yes", action="store_true", help="confirm")
    bk = sub.add_parser("backup", help="copy the database file")
    bk.add_argument("target")
    args = parser.parse_args(argv)
    if args.command == "backup":
        return backup(args.target)
    db = Database(get_settings().database_url)
    if args.command == "seed-demo":
        return seed_demo(db)
    if not args.yes:
        print("wipe-data deletes everything; add --yes to confirm", file=sys.stderr)
        return 1
    return wipe_data(db)


if __name__ == "__main__":
    sys.exit(main())
