# DebateBoard (beta)

DebateBoard (English interface) lets a facilitator run a classroom debate as an argument graph and decide the outcome with a transparent, deterministic calculation (DF-QuAD). Participants add arguments for their team, the facilitator weights them, and the result screen explains which arguments decided the debate.

- **Repository:** https://github.com/batelbak/argument-graph-classroom
- **Team:** Batel Bakala, Sapir Aharoni, Moriya Cohen
- **Course:** Spec-Driven Development in the AI Era, BGU, October 2026 semester
- **Milestone:** Beta version, 2027-01-04
- **License:** MIT (`LICENSE`); third-party components in `THIRD_PARTY.md`

## User scenarios

1. A facilitator registers, creates a debate with a central claim, and assigns registered participants to the Pro and Con teams.
2. Participants add arguments that support or attack the claim or another argument. The side rule (BR-20) decides which relation is allowed, so the form never asks for it.
3. The facilitator sets a base weight between 0 and 1 for each argument and can preview the result privately.
4. The facilitator closes the debate. The result is calculated and stored, and the debate becomes read-only.
5. Everyone in the debate sees the winner, the strength of the claim, the impact of every argument, and their own feedback (strengthened or weakened, and who attacked them).

Scope and out-of-scope items are in `.kiro/steering/product.md`. Specs are in `.kiro/specs/<feature>/` (requirements, design, tasks), and the shared design is in `.kiro/specs/system-design.md`.

## Prerequisites

- Windows 10 or later (the beta was tested on Windows 11 only).
- Python 3.12.
- uv 0.14 or later. If `uv` is not on your PATH, install it with `py -3.12 -m pip install --user uv` and write `py -3.12 -m uv` wherever this README says `uv`.

## Install and run

From the project folder:

```
uv sync                                  # creates .venv from uv.lock
copy .env.example .env                   # then edit CONTACT_EMAIL if you like
uv run alembic upgrade head              # creates debateboard.db
uv run python -m app.cli seed-demo       # synthetic demo accounts and one demo debate
uv run uvicorn app.main:app              # http://127.0.0.1:8000
```

`seed-demo` refuses to run when the database already has users. To start again: `uv run python -m app.cli wipe-data --yes`, then `seed-demo` again.

### Configuration (`.env`)

| Variable | Default | Meaning |
|---|---|---|
| `APP_ENV` | `dev` | `dev` or `prod`; seed-demo and the MCP server need `dev` |
| `DATABASE_URL` | `sqlite:///./debateboard.db` | SQLite file |
| `COOKIE_SECURE` | `false` | Set `true` only when the site is served over HTTPS |
| `LOG_LEVEL` | `INFO` | Log level |
| `CONTACT_EMAIL` | `team@example.com` | Contact shown in the registration privacy notice |
| `MCP_*_EMAIL`, `MCP_*_PASSWORD` | see `.env.example` | Demo accounts created by seed-demo and used by the MCP server |

`.env` is ignored by Git. Never put real passwords or personal data in it or in the repository.

## Demonstration steps

The demo data is invented (REQ-NFR-14). Demo passwords are in `.env.example`; the two extra participants `maya@demo.example` (Pro) and `yoni@demo.example` (Con) use `change-me-demo`. The facilitator is `owner@demo.example` / `change-me-owner`.

`seed-demo` creates 7 debates:

| Debate | Arguments | State | Use it to show |
|---|---|---|---|
| Phones at school | 14, four levels | open | the graph with P/C labels, the argument key, the add-argument form |
| Four-day school week | 6 | closed (Con wins, 0.365) | the result screen and participant feedback |
| School uniforms | 5 | open | weights and the owner preview |
| AI tools in exams | 7 | closed (tie, 0.500) | a tie: support and attack on the claim are equal |
| Longer midday break | 4 | open | a small debate |
| Written feedback instead of grades | 3 | open | a small debate |
| Homework | 2 | open | the chain example of REQ-CALC-3 (claim strength 0.560) |

1. Log in as the facilitator. Open "Homework" and choose "Preview the result": claim strength 0.560, Pro wins; the calculation box shows `σ = 0.500 + 0.500·(0.120 − 0.000) = 0.560`.
2. Open "Phones at school". In "Participants and teams" you can add any registered participant by email. Click a node in the graph: the node and its neighbours are highlighted and the full text appears in the argument key.
3. In a private window, log in as `con@demo.example`. Use "Add a Con argument": choose P1 as the target; the form shows "Your argument will attack P1". Add it.
4. Back as the facilitator, set the weight of the new argument and preview again. Then choose "Close the debate" and confirm in the dialog.
5. As `pro@demo.example`, open the result: "My arguments" shows which of your arguments were strengthened or weakened and who attacked them. Any change to the closed debate is refused.

New users register at `/register`. The privacy notice is shown next to the form; there is no checkbox (requirements v1.2). Use invented names and emails.
## Tests

```
uv run pytest                        # all tests
uv run pytest -m perf                # performance test only (REQ-NFR-1)
uv run ruff check                    # lint
uv run python scripts/check_traceability.py   # requirement IDs, matrix rows and tests
```

Latest results (2026-12-31, Windows 11, Python 3.12.3): see "Test results" at the end of this file. Test names contain the requirement ID (`test_req_calc_3_...`), and `docs/traceability.md` lists the tests of every requirement.

| Folder | Content |
|---|---|
| `tests/unit/` | DF-QuAD engine (hand-computed examples and property tests), tree and side rules, Skill-generated scenario tests |
| `tests/integration/` | API and HTML routes on a temporary SQLite file with a fake clock; security, privacy and authorization checks; MCP server against the real app and against a stub API |
| `tests/scenarios/` | Scenarios of the `debate-scenario-to-tests` Skill (`.kiro/skills/`) |

## MCP server (debate-graph)

Development tooling for Kiro: it reads demo debates, adds arguments as the Pro or Con demo account, reads strengths and finds unattacked arguments, always through the JSON API (`mcp-debate-graph/design.md`). It runs only with `APP_ENV=dev` and reads its settings from the process environment.

1. Run the app and `seed-demo` as above.
2. Set `APP_ENV`, `DEBATEBOARD_API_URL` and the six `MCP_*` variables in your user environment, then restart Kiro.
3. Add this to `.kiro/settings/mcp.json` (not created in the beta; it needs team approval):

```json
{
  "mcpServers": {
    "debate-graph": {
      "command": "uv",
      "args": ["run", "python", "-m", "mcp_server"],
      "env": { "APP_ENV": "dev", "DEBATEBOARD_API_URL": "http://127.0.0.1:8000" },
      "disabled": false,
      "autoApprove": ["get_debate", "get_strength", "find_unattacked"]
    }
  }
}
```

Tool calls are logged without secrets or argument text in `logs/mcp_calls.log`.

## Data, privacy and AI use

- Stored personal data: display name, email, password hash (argon2id), role, team membership, argument text. No analytics, no tracking, no client IP addresses in the database or the application log (`legal-privacy.md`).
- Retention: debates and accounts are kept until the end of the course semester and then deleted with `uv run python -m app.cli wipe-data --yes`.
- Backup: `uv run python -m app.cli backup backups/debateboard.db`.
- The result is a computation over weights set by the facilitator, not an objective judgment; the result screen says so.
- Method: Rago, Toni, Aurisicchio, Baroni. Discontinuity-Free Decision Support with Quantitative Argumentation Debates. KR 2016.
- The code, tests and documents were written with AI assistance (Kiro). The team reviewed them and is responsible for them.

## Known issues

1. **No browser tests yet.** There are no Playwright, accessibility (axe) or layout tests. REQ-NFR-2, 16, 17 and 18 are implemented in the templates but not verified automatically.
2. **HTMX is not used yet.** It is vendored, but the pages use plain form posts with a full page reload. Errors on the debate page are shown after a redirect, so the text typed into a failed form is lost.
3. **Deleting an argument has no confirmation dialog** (only closing the debate has one), against `ui.md`.
4. **The graph was checked only in Chrome and Edge on Windows;** the argument key and the list always show the full text.
5. **Malformed JSON is reported before authentication.** FastAPI parses the JSON body before the route dependencies run, so a request with broken JSON and no session gets 422 instead of 401. Valid JSON follows the precedence of `tech.md`.
6. **Rate limits are in memory.** They reset when the server restarts, and the server must run with one worker (D-14).
7. **The MCP server uses `mcp` 1.x** (pinned below 2, where `FastMCP` was renamed). The Kiro configuration file is not created and the live demonstration in Kiro has not been recorded.
8. **The DF-QuAD formulas were not yet compared with the paper by hand.** The engine follows BR-12 to BR-17 and agrees with the Skill's independent reference implementation, but the source check (`system-design.md` section 8, item 8) is open.
9. **Only tested on Windows.** No Linux run, no CI.
10. **No CI yet.** The code is on GitHub (`batelbak/argument-graph-classroom`), but lint and tests run only on the team's machine.
11. Fixed during the beta: `wipe-data` failed because `nodes.target_id` is `ON DELETE RESTRICT`; it now deletes arguments leaves first, and `test_req_nfr_23_wipe_data_empties_every_table` covers it.
12. Tests print a `StarletteDeprecationWarning` from the test client; it has no effect on the results.

## Remaining work (to the final submission, 2027-01-11)

| Item | Requirements | Task |
|---|---|---|
| Push to GitHub before each milestone (repository created 2026-12-31) | tech.md | non-functional 9 |
| CI on Windows and Ubuntu: lint, tests, secret scan, `pip-audit` | REQ-NFR-4, 12, 21 | non-functional 9 |
| Playwright: journey, graph time, 1280 and 360 px, no external requests | REQ-NFR-2, 16, 18, 27 | non-functional 5 |
| Accessibility scan and keyboard test | REQ-NFR-17 | non-functional 6 |
| Load test with 20 users | REQ-NFR-3 | non-functional 7 |
| Enforce the coverage limits in CI (measured: 87% overall, 99% in `app/domain`) | REQ-NFR-19 | non-functional 8 |
| Concurrency test for delete and add-child | REQ-ARG-23 | argument-graph 2.1 |
| Delete confirmation, HTMX partial updates, loading states | ui.md, D-2, REQ-NFR-18 | argument-graph 2.2, auth-and-debates 4.1 |
| Paper check of BR-12, BR-13 and the citation | BR-12, BR-13 | dfquad-result 1.1 |
| MCP configuration in Kiro and recorded demonstration | REQ-MCP-* | mcp-debate-graph 5 |
| Kiro hooks: lint on save, traceability check, diagram export | course criterion J | non-functional 10 |
| Demo deployment over HTTPS | REQ-NFR-20, 24 | non-functional 11 |
| Clean-machine setup check; review of demo data | REQ-NFR-14, 20 | non-functional 12 |
| Slides, retrospective (`docs/retrospective.md`), final README | course section 5 | |

## Test results

Run on 2026-12-31, Windows 11, Python 3.12.3, from a fresh `uv sync`:

| Check | Result |
|---|---|
| `uv run pytest` | 163 passed, 0 failed (1 deprecation warning from the test client) |
| `uv run pytest --cov=app --cov=mcp_server` | 87% of statements overall; `app/domain` 99% (dfquad 100%, tree 97%); lowest: `app/web/pages.py` 62%, `app/cli.py` 34% |
| `uv run ruff check` | All checks passed |
| `scripts/check_traceability.py` | 110 requirements, 99 with at least one test; 6 Must requirements without a test: REQ-NFR-2, 4, 14, 17, 19 (coverage measured, not yet enforced), 20 (see Remaining work) |
| Manual end-to-end run | `alembic upgrade head`, `seed-demo`, `uvicorn` on port 8765; over HTTP: health check, login, preview 0.56, all pages and static files, close through the HTML form, participant sees Pro, 0.56 and "weakened" |

The Skill-generated scenario tests (`tests/unit/test_scenario_*.py`) were run against the engine for the first time in the beta: all 12 pass, so the engine agrees with the Skill's independent reference implementation on the three scenarios.