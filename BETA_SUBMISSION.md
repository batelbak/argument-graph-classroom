# DebateBoard: Beta version submission

- **Repository:** https://github.com/batelbak/argument-graph-classroom
- **Milestone:** Beta version, due 2027-01-04
- **Team:** Batel Bakala, Sapir Aharoni, Moriya Cohen

## Where each required part is

| Required for the beta | Where |
|---|---|
| Runnable end-to-end beta | `README.md`: "Install and run" and "Demonstration steps" |
| Current specs and tasks | `.kiro/specs/<feature>/requirements.md`, `design.md`, `tasks.md`; shared design in `.kiro/specs/system-design.md`; steering in `.kiro/steering/` |
| Basic automated tests | `tests/` (163 passing, `uv run pytest`); requirement-to-test links in `docs/traceability.md` |
| Setup instructions | `README.md`: "Prerequisites", "Install and run", "Configuration" |
| Known issues | `README.md`: "Known issues" |
| Remaining-work list | `README.md`: "Remaining work", and the open items in each `tasks.md` |

## Quick start

```
uv sync
copy .env.example .env
uv run alembic upgrade head
uv run python -m app.cli seed-demo
uv run uvicorn app.main:app
```

Open http://127.0.0.1:8000 and log in as `owner@demo.example` / `change-me-owner` (facilitator) or `pro@demo.example` / `change-me-pro` (participant). All demo data is invented.