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

# Demo debates, created in this order (the last one is shown first). Each argument:
# (key, author, target key or None for the claim, relation, base weight, text). All content is invented.
DEBATES = [
    (
        "Homework",
        "Homework should be optional",
        False,
        [
            ("B", "pro", None, "SUPPORT", 0.6, "Students learn better when they choose to practise"),
            ("L", "con", "B", "ATTACK", 0.8, "Many students would simply skip practice"),
        ],
    ),
    (
        "Written feedback instead of grades",
        "Teachers should give written feedback instead of number grades",
        False,
        [
            ("G1", "pro", None, "SUPPORT", 0.6, "Feedback tells students what to improve; a number does not"),
            ("G2", "con", None, "ATTACK", 0.6, "Universities and parents need grades they can compare"),
            (
                "G3",
                "maya",
                "G2",
                "ATTACK",
                0.3,
                "Feedback during the year and one final grade can work together",
            ),
        ],
    ),
    (
        "Longer midday break",
        "The midday break should be 45 minutes instead of 20",
        False,
        [
            ("R1", "pro", None, "SUPPORT", 0.7, "Physical activity improves focus in afternoon lessons"),
            ("R2", "con", None, "ATTACK", 0.5, "The school day would end later"),
            (
                "R3",
                "maya",
                "R2",
                "ATTACK",
                0.4,
                "Ten minutes can come from shorter transitions between lessons",
            ),
            ("R4", "yoni", None, "ATTACK", 0.3, "Longer unsupervised breaks lead to more conflicts"),
        ],
    ),
    (
        "AI tools in exams",
        "Students should be allowed to use AI tools in exams",
        True,
        [
            (
                "I1",
                "pro",
                None,
                "SUPPORT",
                0.6,
                "Exams should test what people will do at work, where AI is available",
            ),
            (
                "I2",
                "con",
                None,
                "ATTACK",
                0.8,
                "An exam must show what the student knows, not what the tool knows",
            ),
            (
                "I3",
                "maya",
                "I2",
                "ATTACK",
                0.5,
                "Open-book exams already test understanding instead of memory",
            ),
            ("I4", "yoni", "I3", "ATTACK", 0.6, "An AI tool can write the whole answer; a book cannot"),
            ("I5", "pro", "I1", "SUPPORT", 0.4, "Learning to check AI answers is an important skill"),
            ("I6", "con", "I1", "ATTACK", 0.5, "Not every student can afford the same AI tools"),
            ("I7", "maya", "I6", "ATTACK", 0.4, "The school could provide one approved tool for everyone"),
        ],
    ),
    (
        "School uniforms",
        "School uniforms should be required",
        False,
        [
            ("U1", "pro", None, "SUPPORT", 0.6, "Uniforms reduce social pressure about clothes"),
            ("U2", "con", None, "ATTACK", 0.6, "Clothing is a way for students to express themselves"),
            (
                "U3",
                "maya",
                "U2",
                "ATTACK",
                0.4,
                "Students can express themselves through clubs, art and opinions",
            ),
            ("U4", "yoni", "U1", "ATTACK", 0.5, "The pressure just moves to shoes, bags and phones"),
            ("U5", "pro", "U1", "SUPPORT", 0.5, "Families save money on fashionable clothes"),
        ],
    ),
    (
        "Four-day school week",
        "Schools should move to a four-day week",
        True,
        [
            ("A1", "pro", None, "SUPPORT", 0.7, "A long weekend reduces burnout for students and teachers"),
            ("B1", "con", "A1", "ATTACK", 0.5, "Longer school days would make students even more tired"),
            ("A2", "maya", "B1", "ATTACK", 0.4, "In pilot schools the days were only 45 minutes longer"),
            ("B2", "yoni", None, "ATTACK", 0.8, "Working parents would need childcare on the fifth day"),
            ("A3", "pro", "B2", "ATTACK", 0.5, "Community programmes could run activities on that day"),
            ("B3", "con", None, "ATTACK", 0.6, "Younger students forget more over a three-day break"),
        ],
    ),
    (
        "Phones at school",
        "Mobile phones should be banned at school",
        False,
        [
            (
                "P1",
                "pro",
                None,
                "SUPPORT",
                0.8,
                "Phones hurt concentration in class: notifications pop up every few minutes",
            ),
            (
                "C1",
                "con",
                "P1",
                "ATTACK",
                0.5,
                "Silent mode and clear class rules can work instead of a full ban",
            ),
            (
                "P2",
                "maya",
                "C1",
                "ATTACK",
                0.6,
                "Studies show that even a silent phone on the desk distracts students",
            ),
            (
                "P3",
                "maya",
                "P1",
                "SUPPORT",
                0.7,
                "Teachers report lower participation when phones are on the desk",
            ),
            (
                "P4",
                "pro",
                None,
                "SUPPORT",
                0.6,
                "Screen-free breaks encourage play and conversation between students",
            ),
            (
                "C2",
                "yoni",
                "P4",
                "ATTACK",
                0.4,
                "Students also keep in touch with friends through their phones",
            ),
            ("C3", "con", None, "ATTACK", 0.7, "Parents need to reach their children in an emergency"),
            ("P5", "pro", "C3", "ATTACK", 0.6, "In an emergency parents can call the school office"),
            (
                "C4",
                "yoni",
                "P5",
                "ATTACK",
                0.5,
                "In a real emergency the office is busy and not always available",
            ),
            ("C5", "con", "C3", "SUPPORT", 0.5, "For students with medical needs the phone is essential"),
            (
                "C6",
                "yoni",
                None,
                "ATTACK",
                0.6,
                "The phone is a learning tool: dictionary, calculator and search",
            ),
            ("P6", "maya", "C6", "ATTACK", 0.5, "The school can provide computers and tablets for lessons"),
            (
                "C7",
                "con",
                "C6",
                "SUPPORT",
                0.4,
                "Using technology responsibly is a skill students need to practise",
            ),
            (
                "P7",
                "pro",
                "C7",
                "ATTACK",
                0.3,
                "Responsible use can be taught in dedicated lessons, without phones all day",
            ),
        ],
    ),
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
    owner = s.auth.register("Noa Levi", acc.mcp_owner_email, acc.mcp_owner_password, "FACILITATOR")
    people = {
        "pro": (acc.mcp_pro_email, acc.mcp_pro_password, "Daniel"),
        "con": (acc.mcp_con_email, acc.mcp_con_password, "Tamar"),
        "maya": ("maya@demo.example", EXTRA_PASSWORD, "Maya"),
        "yoni": ("yoni@demo.example", EXTRA_PASSWORD, "Yoni"),
    }
    for email, password, name in people.values():
        s.auth.register(name, email, password, "PARTICIPANT")
    user = {k: s.auth.login(e, p).user for k, (e, p, _n) in people.items()}
    side = {"pro": "PRO", "maya": "PRO", "con": "CON", "yoni": "CON"}
    for title, claim, close, arguments in DEBATES:
        created = s.debates.create(owner, title, claim)
        did = created["id"]
        for k in people:
            s.debates.assign(owner, did, people[k][0], side[k])
        ids: dict[str, int] = {}
        for key, author, target, relation, weight, text in arguments:
            target_id = created["claim"]["id"] if target is None else ids[target]
            ids[key] = s.arguments.add(user[author], did, text, target_id, relation)["id"]
            s.weights.set_weight(owner, did, ids[key], weight)
        result = s.debates.close(owner, did) if close else s.results.get_result(owner, did)
        state = "closed" if close else "open"
        print(
            f"debate {did}: {title} ({len(arguments)} arguments, {state},"
            f" {result['claim_strength']:.3f} {result['winner']})"
        )
    print("seeded 5 demo accounts and", len(DEBATES), "debates")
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
    sub.add_parser("seed-demo", help="create synthetic demo accounts and demo debates")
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
