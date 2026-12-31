# Design: Non-Functional Requirements

Version 1.0 | Date: 2026-12-17 | Requirements: `non-functional/requirements.md` v1.0
Shared mechanisms: `.kiro/specs/system-design.md` (security 4.2, error precedence 4.1, transactions 5).

## 1. Overview

Most non-functional requirements are met by mechanisms designed elsewhere and are proven by tests, scripts and CI checks. This document maps every REQ-NFR to the mechanism that meets it and the artifact that verifies it, and designs the shared quality tooling: test layout, scripts and the CI pipeline.

## 2. Requirement to mechanism and verification

| Requirement | Mechanism | Verification artifact |
|---|---|---|
| NFR-1 Result in under 1 s for 200 arguments | Linear engine, D-8 | `tests/integration/test_performance.py` (marker `perf`): deep chain and wide star of 200, 10 runs each, slowest under 1 s |
| NFR-2 Graph of 100 arguments in under 2 s | Cytoscape, one JSON request | Playwright: time from navigation to `window.graphReady` |
| NFR-3 95% of requests under 500 ms with 20 users | Short transactions, SQLite pragmas | `scripts/load_test.py`: 20 concurrent `httpx` clients for 60 s on a seeded 100-argument debate, prints the 95th percentile |
| NFR-4 Same result on every OS | D-8 fixed order | CI matrix on Ubuntu 22.04 and Windows runs the hand-computed tests |
| NFR-5 No 5xx for bad input | Pydantic, error handler | `tests/integration/test_bad_input.py`: every write route from the app's route table gets an empty body, wrong types, unknown fields, 1 MB text, Unicode edge cases |
| NFR-6 Consistent writes | One transaction per use case | Failure injected after the calculation in close |
| NFR-7 Password hashes | argon2id | Stored value starts with `$argon2id$` and differs from the password |
| NFR-8, NFR-24 Cookie flags | Session cookie settings | `Set-Cookie` checked with `COOKIE_SECURE` false and true |
| NFR-9 Authorization on every request | `load_for_member`, role checks | `tests/integration/test_authorization_matrix.py` (section 3) |
| NFR-10 No HTML from user text | Jinja2 autoescape, `tojson`, Cytoscape data labels | Playwright: argument `<script>alert(1)</script>`; test fails if a browser dialog opens; text visible literally |
| NFR-11 Parameterized SQL | SQLAlchemy | `' OR 1=1 --` in every text field is stored and shown literally |
| NFR-12 No secrets in the repository | `.env` ignored | `detect-secrets` on the working tree in CI; `gitleaks` on the full history before each milestone |
| NFR-13 Minimal personal data | Schema in system design 2.2 | Test compares the SQLAlchemy metadata columns with an allow-list |
| NFR-14 Synthetic data only | Seed uses a fixed list of invented names | Review checklist before each milestone |
| NFR-15 English, LTR | Base template `<html lang="en" dir="ltr">` | Test over all HTML routes |
| NFR-16 Layout at 1280 and 360 px | CSS, graph area scrolls on its own | Playwright: `scrollWidth <= clientWidth` at both widths |
| NFR-17 Contrast, keyboard, names | Native controls, `<dialog>`, `<details>`, list view (D-11) | axe scan of the main pages; keyboard-only test of the close dialog |
| NFR-18 Empty, loading, error states | Template partials, `hx-indicator` | Playwright on the debate list and the debate page |
| NFR-19 Coverage | Test naming rule | `pytest --cov=app --cov-fail-under=80` and a second report for `app/domain` with `--fail-under=95`; `scripts/check_traceability.py` lists Must requirements without a test |
| NFR-20 Reproducible setup | README, `uv.lock`, `.env.example` | CI starts from a clean checkout; one team member follows the README on a clean machine before the beta and records the result |
| NFR-21 Platforms and browsers | No OS-specific code | CI matrix; manual demo flow in Chrome, Firefox, Edge recorded in `docs/test-results.md` |
| NFR-22 Dependency record | `THIRD_PARTY.md`, `LICENSE` | `scripts/check_third_party.py` compares `uv.lock` and `app/static/vendor/` with `THIRD_PARTY.md` |
| NFR-23 Retention | `uv run python -m app.cli wipe-data --yes` | Test runs the command and checks that all data tables are empty; README states the policy |
| NFR-25 CSRF | Double-submit (system design 4.2) | POST without token and with a wrong token, both 403 and no change |
| NFR-26 No secrets in logs | Logging rules; Uvicorn access log disabled (system design 4.2) | Test captures all log output during register, login, add argument and searches for password, cookie value, argument text and the test client's IP address; a second check confirms the `uvicorn.access` logger is disabled |
| NFR-27 No tracking | Vendored libraries, no CDN | Playwright records every request of the main pages; all go to the app's host |
| NFR-28 Database unavailable | Handler for `OperationalError`, `busy_timeout` | Connection replaced by one that raises; a second connection holds the write lock for 6 s; both give 503 without a stack trace |
| NFR-29 Body over 100 KB | Size middleware | 101 KB gives 413 and no change; 99 KB is processed |
| NFR-30 Error precedence | Check placement (system design 4.1) | The three examples in the requirement plus a parametrized test over the order |
| NFR-31 Traceability record | `docs/traceability.md` | `scripts/check_traceability.py` (section 4) |

## 3. Authorization matrix (REQ-NFR-9)

`tests/integration/authz_matrix.py` holds a table with one row per endpoint and one expected outcome per actor:

| Actor | Meaning |
|---|---|
| Anonymous | No session |
| Outside Participant | Logged-in Participant who is not a member |
| Outside Facilitator | Logged-in Facilitator who is not the owner |
| Member Participant | Assigned to the debate |
| Owner | Facilitator who created the debate |

The test runs every row for every actor, on an open and on a closed debate, and compares the status with the table (401, 404, 403, 409 or success). A second test reads the app's route table and fails if a route under `/api/debates` has no row, so new endpoints cannot be added without an authorization decision.

## 4. Traceability check (REQ-NFR-19, REQ-NFR-31)

`scripts/check_traceability.py`:
1. Reads every requirement ID and priority from `.kiro/specs/*/requirements.md` (headings `#### REQ-...`).
2. Reads the rows of `docs/traceability.md`.
3. Collects test function names from `tests/` and maps `test_req_arg_4_...` to `REQ-ARG-4`.
4. Fails if a requirement has no row, if a row has no requirement, or (from the beta on) if a Must requirement has no test.

## 5. Test layout

| Folder | Content | Runs |
|---|---|---|
| `tests/unit/` | Domain engine, tree, rules, MCP tools with a stub API | Every save of a test file (Kiro hook) and in CI |
| `tests/integration/` | API and HTML routes with `TestClient`, SQLite in a temporary file, `FakeClock`; marker `perf` for performance tests | CI |
| `tests/e2e/` | Playwright with Chromium against a running server on a seeded database | CI job and before each milestone |

Shared fixtures in `tests/conftest.py`: app factory with a temporary database, `FakeClock`, users for each actor of the authorization matrix, a seeded debate with the chain example.

## 6. CI pipeline

The remote Git host is not chosen yet. If it is GitHub, the pipeline is a GitHub Actions workflow `.github/workflows/ci.yml`. Steps:

| Job | Runner | Steps |
|---|---|---|
| `checks` | Ubuntu 22.04 | `uv sync`, `uv run ruff check`, `uv run ruff format --check`, `detect-secrets`, `pip-audit`, `scripts/check_third_party.py`, `scripts/check_traceability.py` |
| `tests` | Ubuntu 22.04 and Windows (matrix) | `uv sync`, `uv run alembic upgrade head` on a temporary database, `uv run pytest tests/unit tests/integration` with both coverage limits |
| `e2e` | Ubuntu 22.04 | `uv run playwright install chromium`, start the app on a seeded database, `uv run pytest tests/e2e` |

Performance limits are defined for the reference laptop (A-11). CI machines differ, so in CI the performance tests run with the same limits as an early warning, and the official measurement is taken on the reference laptop and written to `docs/test-results.md`.

## 7. Kiro hooks

Hooks are created with Kiro's hook editor, which stores one file per hook in `.kiro/hooks/` (`structure.md`) and sets the file format. The names below are the hook names.

| Hook name | Event | Action | Why it helps |
|---|---|---|---|
| `lint-on-save` | Save of a `.py` file | `uv run ruff check` on the file | Required by `tech.md`; finds problems in AI-generated code at once |
| `traceability-check` | Save of a `requirements.md` or a test file | `scripts/check_traceability.py` | Keeps requirement IDs, the matrix and the tests in sync while specs change |
| `diagram-export` | Save of a `.md` file under `.kiro/` | `python scripts/export_diagrams.py` | Keeps the copies in `docs/diagrams/` identical to the diagrams in steering and specs |

## 8. Defects

Failing tests and review findings are recorded as issues in the team's tracking tool (criterion H of the course guidelines) with the requirement ID. Each fixed defect gets a regression test whose name contains the requirement ID. Open defects at the beta and the final submission are listed in the README as known issues.