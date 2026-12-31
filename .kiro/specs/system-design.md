# DebateBoard: System Design

Version 1.2 | Date: 2026-12-17 | Milestone: Design, due 2026-12-21
Based on: requirements v1.1 (`.kiro/specs/*/requirements.md`), steering (`.kiro/steering/`).

This document holds the design decisions that apply to all features: architecture, data model, API overview, error handling, security, concurrency, design decisions with alternatives, risks and the preliminary task plan. Each feature folder gets a `design.md` with its own interfaces, sequences, error mapping and test strategy, and links back here instead of repeating this content.

| Feature design | Covers |
|---|---|
| `auth-and-debates/design.md` | REQ-AUTH-*, REQ-DEB-* |
| `argument-graph/design.md` | REQ-ARG-* |
| `dfquad-result/design.md` | REQ-CALC-* |
| `mcp-debate-graph/design.md` | REQ-MCP-* |
| `non-functional/design.md` | REQ-NFR-* |

---

## 1. Architecture

One FastAPI process serves HTML pages, HTMX partials and the JSON API. All three call the same services. The DF-QuAD engine and the tree rules are pure functions in `domain/`. SQLite is the only store. The MCP server is a separate process on the developer machine that uses the JSON API like any other client. Deployment is shown in `steering/diagrams.md` (UML Deployment).

### 1.1 Component diagram

```mermaid
flowchart LR
  subgraph Browser
    UI["Jinja2 pages + HTMX"]
    GV["graph_view.js + Cytoscape.js"]
  end
  subgraph App["FastAPI app (app/)"]
    MW["Middleware: body size limit, request log, session, CSRF"]
    WEB["web/: HTML routes, HTMX partials, /api routes, Pydantic schemas, error mapping"]
    SVC["services/: auth, sessions, rate limits, debates, arguments, weights, results"]
    DOM["domain/: dfquad, tree, relation rules"]
    REPO["repositories/: SQLAlchemy"]
  end
  DB[("SQLite file")]
  MCP["mcp_server/ (debate-graph)"]
  UI -->|"forms, HTMX requests"| MW
  GV -->|"GET /api/debates/id"| MW
  MCP -->|"/api JSON"| MW
  MW --> WEB
  WEB --> SVC
  SVC --> DOM
  SVC --> REPO
  REPO --> DB
```

### 1.2 Layer responsibilities

| Layer | Responsibility | Must not |
|---|---|---|
| `web/` | Parse and validate input (Pydantic, `extra="forbid"`), resolve the current user, call one service method, map the result or `AppError` to HTML or JSON | Touch the database, contain business rules |
| `services/` | Transactions, membership and permission checks, business rules (BR-n), call domain functions | Know about HTTP, HTML or JSON |
| `domain/` | Pure logic: DF-QuAD, tree validation, allowed relations | Import I/O, SQLAlchemy, FastAPI, clock, randomness (BR-17) |
| `repositories/` | SQLAlchemy queries, row to dataclass mapping | Enforce business rules |

Services return plain dataclasses. Errors are raised as `AppError(code, http_status, message)`. One exception handler in `web/errors.py` turns them into the JSON error shape for `/api` routes and into the error partial for HTML routes (`tech.md`).

### 1.3 Shared service helpers

- `Clock` protocol (`now() -> datetime`) injected into services. Tests use `FakeClock` to simulate idle sessions and lockouts (REQ-AUTH-6, REQ-AUTH-8, REQ-AUTH-11). The domain never receives it.
- `load_for_member(user, debate_id) -> DebateAccess(debate, role)` where role is `OWNER`, `PRO` or `CON`. It raises `NOT_FOUND` when the debate is missing or the user is not a member (REQ-DEB-16). Every debate-scoped service method starts with it.
- `unit_of_work()` opens one SQLite write transaction with `BEGIN IMMEDIATE` (section 5).

---

## 2. Data model

### 2.1 Entity-relationship diagram

```mermaid
erDiagram
  USERS ||--o{ DEBATES : owns
  USERS ||--o{ MEMBERSHIPS : has
  DEBATES ||--o{ MEMBERSHIPS : has
  DEBATES ||--|{ NODES : contains
  NODES |o--o{ NODES : targets
  USERS |o--o{ NODES : writes
  DEBATES ||--o| RESULTS : has
  RESULTS ||--|{ RESULT_NODES : contains
  USERS ||--o{ SESSIONS : has
  USERS {
    int id PK
    string display_name
    string email UK
    string password_hash
    string role
    datetime created_at
  }
  DEBATES {
    int id PK
    string title
    int owner_id FK
    string status
    datetime created_at
    datetime closed_at
  }
  MEMBERSHIPS {
    int debate_id FK
    int user_id FK
    string side
  }
  NODES {
    int id PK
    int debate_id FK
    string kind
    string text
    float base_weight
    int author_id FK
    string side
    int target_id FK
    string relation
    datetime created_at
    datetime updated_at
  }
  RESULTS {
    int debate_id PK
    string winner
    float claim_strength
    string engine_version
    datetime computed_at
  }
  RESULT_NODES {
    int debate_id FK
    int node_id FK
    float base_weight
    float strength
    float impact
  }
  SESSIONS {
    string token_hash PK
    int user_id FK
    datetime created_at
    datetime last_seen_at
  }
```

Login and registration counters are kept in process memory, not in the database (D-14). The application stores no client IP address, neither in the database nor in its logs (section 4.2).

### 2.2 Tables and constraints

| Table | Key constraints | Requirements |
|---|---|---|
| `users` | `email` unique, stored trimmed and lower case. `role IN ('FACILITATOR','PARTICIPANT')`. `display_name` 1 to 50 characters. | AUTH-1, AUTH-2, AUTH-10, BR-1 |
| `sessions` | Primary key is the SHA-256 of the cookie token, so a copied database does not reveal live sessions. Deleted on logout. | AUTH-4, AUTH-7, AUTH-8 |
| `debates` | `status IN ('OPEN','CLOSED')`. `closed_at` is null while open. | DEB-1, DEB-7, BR-5 |
| `memberships` | Primary key `(debate_id, user_id)`, so a Participant is in at most one team. `side IN ('PRO','CON')`. | DEB-3, DEB-14, BR-4 |
| `nodes` | `kind IN ('CLAIM','ARGUMENT')`. One `CLAIM` per debate (partial unique index). `CLAIM`: author, side, target and relation are null and `base_weight = 0.5`. `ARGUMENT`: all of them are not null. `target_id` references `nodes.id` with `ON DELETE RESTRICT`. `base_weight BETWEEN 0 AND 1`. | ARG-1, ARG-13, ARG-23, BR-7, BR-10, BR-11 |
| `results` | One row per closed debate. `winner IN ('PRO','CON','TIE')`. | CALC-9, BR-19 |
| `result_nodes` | Primary key `(debate_id, node_id)`. One row per node, including the claim (impact is null for the claim). | CALC-9, CALC-14 |

`PRAGMA foreign_keys = ON` and `PRAGMA busy_timeout = 5000` are set on every connection. Alembic creates the schema (`tech.md`).

### 2.3 Differences from the steering class diagram

The class diagram in `steering/diagrams.md` shows the domain concepts. The schema stores two of them more simply:

- **Team** is not a table. The two teams are fixed (BR-3), so a team is the `side` value on `memberships` and `nodes`.
- **Relation** is not a table. Each argument has exactly one relation (BR-7), so `target_id` and `relation` are columns of `nodes`.

See decision D-4. The steering class diagram (`steering/diagrams.md`) shows this model.

### 2.4 Design classes

The main service and domain classes and how they depend on each other. Signatures are in the feature designs.

```mermaid
classDiagram
  class AuthService {
    +register(cmd, client_ip) UserView
    +login(email, password) LoginResult
    +logout(session_token)
    +authenticate(session_token) User
  }
  class RateLimiter {
    +check(key)
    +record_failure(key)
    +clear(key)
  }
  class DebateService {
    +create(user, title, claim) DebateView
    +list_for(user, status) list
    +assign(user, debate_id, email, side) MembershipView
    +close(user, debate_id) StoredResult
  }
  class ArgumentService {
    +add(user, debate_id, text, target_id, relation) ArgumentView
    +edit(user, debate_id, argument_id, text) ArgumentView
    +delete(user, debate_id, argument_id)
  }
  class WeightService {
    +set_weight(user, debate_id, node_id, weight) NodeWeightView
  }
  class GraphQuery {
    +debate_view(user, debate_id) DebateGraphView
  }
  class ResultService {
    +get_result(user, debate_id) ResultView
    +build_snapshot(nodes) Snapshot
  }
  class Access {
    +load_for_member(user, debate_id) DebateAccess
  }
  class Clock {
    <<interface>>
    +now() datetime
  }
  class UnitOfWork {
    +begin_write()
    +commit()
    +rollback()
  }
  class dfquad {
    <<module>>
    +aggregate(values) float
    +combine(v0, va, vs) float
    +decide_winner(claim_strength) Winner
    +compute(nodes) EngineResult
  }
  class tree {
    <<module>>
    +validate_tree(nodes) TreeCheck
  }
  class rules {
    <<module>>
    +allowed_relation(author_side, target_kind, target_side, relation) bool
  }
  AuthService --> RateLimiter
  AuthService --> Clock
  RateLimiter --> Clock
  DebateService --> Access
  DebateService --> ResultService : build_snapshot on close
  DebateService --> UnitOfWork
  DebateService --> Clock
  ArgumentService --> Access
  ArgumentService --> rules
  ArgumentService --> tree
  ArgumentService --> UnitOfWork
  WeightService --> Access
  WeightService --> UnitOfWork
  GraphQuery --> Access
  ResultService --> Access
  ResultService --> dfquad
  ResultService --> Clock
  dfquad --> tree
```

`domain` modules (`dfquad`, `tree`, `rules`) depend on nothing outside `domain`. Services receive `Clock` and `UnitOfWork` from the web layer, so tests replace them.

---

## 3. API overview

All JSON endpoints are under `/api`, use the error shape from `tech.md`, and need a session unless marked public. All state-changing requests need the CSRF header (section 4). The HTML routes call the same service methods and are listed in the feature designs.

| Method and path | Purpose | Requirements | Design |
|---|---|---|---|
| `GET /api/csrf` (public) | Issue the CSRF cookie and return the token | NFR-25 | auth-and-debates |
| `POST /api/auth/register` (public) | Register | AUTH-1, 2, 3, 10, 11 | auth-and-debates |
| `POST /api/auth/login` (public) | Log in, start session | AUTH-4, 5, 6, 10 | auth-and-debates |
| `POST /api/auth/logout` | End session | AUTH-7 | auth-and-debates |
| `GET /api/me` | Current user | AUTH-4, 9 | auth-and-debates |
| `POST /api/debates` | Create debate | DEB-1, 2, 13 | auth-and-debates |
| `GET /api/debates?status=` | List own debates | DEB-5, 17 | auth-and-debates |
| `GET /api/debates/{id}` | Debate with graph | DEB-6, 11, 16, ARG-14, 15, 21 | argument-graph |
| `POST /api/debates/{id}/members` | Assign participant | DEB-3, 4, 14, 15 | auth-and-debates |
| `POST /api/debates/{id}/close` | Close debate | DEB-7, 9, 10, 12, 15 | auth-and-debates |
| `POST /api/debates/{id}/arguments` | Add argument | ARG-1 to 5, 18, 22 | argument-graph |
| `PATCH /api/debates/{id}/arguments/{arg_id}` | Edit text | ARG-7, 8 | argument-graph |
| `DELETE /api/debates/{id}/arguments/{arg_id}` | Delete leaf | ARG-8, 9, 10, 23 | argument-graph |
| `PUT /api/debates/{id}/nodes/{node_id}/weight` | Set base weight | ARG-11, 12, 19, 20 | argument-graph |
| `GET /api/debates/{id}/result` | Stored result (closed) or preview (owner, open) | CALC-7 to 14 | dfquad-result |

---

## 4. Error handling and security

### 4.1 Error precedence

`tech.md` defines the order in which errors win (REQ-NFR-30). The design puts each check in a place where the framework runs it in that order:

| Order | Error | Where it is checked |
|---|---|---|
| 1 | `PAYLOAD_TOO_LARGE` [413] | ASGI middleware, before the body is read (A-16) |
| 2 | `TOO_MANY_ATTEMPTS` [429] | `rate_limit` dependency on login and register routes. For login it reads the `email` field from the raw body before validation; a body without a usable email skips the check and then fails validation. |
| 3 | `UNAUTHENTICATED` [401] | `current_user` dependency |
| 4 | `CSRF_INVALID` [403] | `csrf_check` dependency |
| 5 | `VALIDATION_ERROR` [422] | Pydantic body validation |
| 6 | `NOT_FOUND` [404] | Service, `load_for_member` |
| 7 | `FORBIDDEN` [403] | Service, permission for the member's role |
| 8 | `DEBATE_CLOSED` [409] | Service, status check inside the write transaction |
| 9 | Rule-specific codes | Service and domain |
| any | `SERVICE_UNAVAILABLE` [503] | Exception handler for SQLAlchemy `OperationalError` (REQ-NFR-28) |

Membership is checked in the service, not as a FastAPI dependency, so that body validation (422) always comes before 404. The relative order of FastAPI dependencies and body validation (rows 3 to 5) is framework behavior; task T-1 adds a test that confirms it before other work relies on it.

### 4.2 Security mechanisms

| Concern | Mechanism | Requirements |
|---|---|---|
| Passwords | `argon2-cffi`, argon2id default parameters. Unknown email still runs one dummy hash verification, so response time does not reveal whether the email exists. | NFR-7, AUTH-5 |
| Sessions | Random 32-byte token in cookie `db_session` (`HttpOnly`, `SameSite=Lax`, `Secure` when `COOKIE_SECURE=true`). Server stores its hash. Idle timeout 60 minutes checked on each request against `last_seen_at`. `last_seen_at` is updated on every authenticated request, so the idle time is exact (REQ-AUTH-8). The update is one short `UPDATE` by primary key; its effect on response times is measured by the load test of REQ-NFR-3. | AUTH-4, 7, 8, NFR-8, NFR-24 |
| CSRF | Double-submit token. `GET /api/csrf` and every HTML page set cookie `db_csrf`. Requests with method POST, PUT, PATCH or DELETE must send the same value in header `X-CSRF-Token` (HTMX via a global `hx-headers`, plain forms via a hidden field). Compared with `hmac.compare_digest`. The token is rotated at login. The server stores nothing for CSRF. | NFR-25 |
| Authorization | Every debate-scoped service call goes through `load_for_member` and an explicit role check. Matrix test in the non-functional design. | NFR-9, DEB-6, DEB-16 |
| Output encoding | Jinja2 autoescape on. Graph data embedded with the `tojson` filter inside `<script type="application/json">`. Cytoscape labels are set as data, not HTML. | NFR-10 |
| SQL | SQLAlchemy with bound parameters only. | NFR-11 |
| Body size | Middleware rejects `Content-Length` above 100 KB and stops reading a streamed body that passes the limit. | NFR-29 |
| Logging | Uvicorn's own access log is turned off at startup in `app/main.py` (logger `uvicorn.access` disabled), because its default format starts with the client IP address and port. This keeps the documented start command unchanged. Instead, a request-log middleware writes one line per request: method, route template (no query string), status, duration, request id. No client IP, request bodies, cookies or passwords are logged. | NFR-26, NFR-13 |
| Secrets | Settings from environment through `pydantic-settings`. `.env` is git-ignored, `.env.example` has placeholders. | NFR-12 |

### 4.3 Configuration (`.env.example`)

| Variable | Example | Purpose |
|---|---|---|
| `APP_ENV` | `dev` | `dev` or `prod`. The MCP server starts only with `dev` (A-9). |
| `DATABASE_URL` | `sqlite:///./debateboard.db` | Database file |
| `COOKIE_SECURE` | `false` | `true` when served over HTTPS. `false` for the local demo over `http://127.0.0.1`. |
| `LOG_LEVEL` | `INFO` | Log level |
| `CONTACT_EMAIL` | `team@example.com` | Team contact shown in the registration notice (REQ-AUTH-3, A-12) |

MCP variables are listed in `mcp-debate-graph/design.md`.

---

## 5. Concurrency and transactions

SQLite allows one writer at a time. Every write use case runs in one transaction started with `BEGIN IMMEDIATE`, which takes the write lock at the start. All checks (membership, status, target exists, has children, argument count) run inside that transaction. Two writes on the same debate therefore run one after the other, and the second one sees the result of the first.

- **Close and a concurrent add (REQ-DEB-12):** if the add runs first, the close calculates with the new argument. If the close runs first, the add sees `CLOSED` and returns `DEBATE_CLOSED`. The stored result always matches the stored graph.
- **Delete and a concurrent add of a child (REQ-ARG-23):** the second one sees the effect of the first and fails with `HAS_CHILDREN` or `TARGET_NOT_FOUND`. `ON DELETE RESTRICT` on `target_id` is a second guard.
- **Failure part-way (REQ-NFR-6, REQ-DEB-9):** any exception rolls back the whole transaction.
- **Lock wait (REQ-NFR-28):** `busy_timeout = 5000` ms. A writer that waits longer gets `OperationalError`, mapped to `SERVICE_UNAVAILABLE` [503].

The Python `sqlite3` driver does not start transactions with `BEGIN IMMEDIATE` by default. The connection is configured so that SQLAlchemy emits `BEGIN IMMEDIATE` at the start of each write transaction. Task T-2 includes a test that two concurrent writers are serialized.

---

## 6. Design decisions

| ID | Decision | Alternatives considered | Reason |
|---|---|---|---|
| D-1 | Python 3.12, FastAPI, Pydantic v2 | TypeScript, Node.js, Fastify, Zod | The team is strongest in Python (`tech.md`). One language for server, pages, MCP server and tests. Pydantic gives validation and an OpenAPI description. Cost: no shared types with browser code, which is small here because the browser script only draws the graph. |
| D-2 | Server-rendered Jinja2 with HTMX, Cytoscape.js only for the graph | React SPA with React Flow | No frontend build step, one toolchain (`uv`), fewer moving parts for reproducible setup (REQ-NFR-20). The app has few interactive screens. Cost: less rich client interaction. |
| D-3 | SQLite | PostgreSQL | Zero setup for reviewers (REQ-NFR-20). Load is a classroom (REQ-NFR-3, 20 users). Cost: one writer at a time, handled by section 5. |
| D-4 | One `nodes` table with inline target and relation; side on memberships | Separate `teams` and `relations` tables as in the conceptual class diagram | Each argument has exactly one relation and there are always two teams, so separate tables add joins without adding rules. The constraints in 2.2 enforce BR-7 and BR-11 in the database. |
| D-5 | Server-side sessions in the database | Signed JWT or signed cookie session | Logout must make the cookie useless (REQ-AUTH-7) and idle expiry needs `last_seen_at` (REQ-AUTH-8). Both need server state. |
| D-6 | Serialized writes with `BEGIN IMMEDIATE` | Optimistic locking with a version column and retry | Simpler to reason about and test. Throughput is not a concern at classroom scale. |
| D-7 | Store a full result snapshot on close (`results`, `result_nodes`, `engine_version`) | Recalculate on every view | BR-19 and REQ-CALC-14: later code changes must not change historical results. |
| D-8 | Iterative bottom-up engine; children always processed in ascending node id | Recursive evaluation in read order | Recursion fails on a 1000-deep chain (REQ-CALC-3). Floating-point addition is not associative, so a fixed order makes results identical whatever order rows are read in (REQ-CALC-6, REQ-NFR-4). |
| D-9 | MCP server calls the JSON API | MCP server reads the database | Business rules stay in one place (REQ-MCP-2, `tech.md`). |
| D-10 | MCP server uses three demo accounts: the owner, a Pro participant and a Con participant | One configured user | With one account the tools cannot work together: an owner cannot add arguments (A-6), a Participant cannot see strengths of an open debate (REQ-CALC-8), and one Participant can add arguments for one side only (BR-4). Requirements v1.1: REQ-MCP-6 and REQ-MCP-14. |
| D-11 | Cytoscape.js `breadthfirst` layout plus an accessible nested-list view of the same tree | Graph only | A canvas graph cannot be read by a screen reader or used by keyboard (REQ-NFR-17). The list shows the same data. |
| D-12 | One result endpoint: stored result when closed, preview for the owner when open | Separate `/preview` endpoint | One place for the visibility rule (REQ-CALC-8). The response has `"preview": true` or `false`. |
| D-13 | Small own CSRF middleware (double-submit) | Third-party CSRF package | The scheme is short and must also cover HTMX headers and the MCP client. It is tested directly by REQ-NFR-25. Revisit if review finds a gap. |
| D-14 | Own in-memory rate limiter with an injected clock | `slowapi` (IP based, in memory); a `rate_limits` database table | Login lockout is per email, not per IP (REQ-AUTH-6), and tests need a fake clock. A database table would store client IP addresses, which `legal-privacy.md` does not allow (REQ-NFR-13). Cost: counters reset on restart, and the app must run as one process (section 11). |
| D-15 | Demo hosting: one container with a persistent volume and managed HTTPS | Team laptop with an HTTPS tunnel; university server | See section 11. |

---

## 7. Dependencies (planned)

Licenses must be checked against the installed version when each dependency is added to `THIRD_PARTY.md` (REQ-NFR-22). The column shows the license each project states publicly, as far as known at design time.

| Package | Use | Expected license |
|---|---|---|
| fastapi, uvicorn | Web framework, server | MIT, BSD-3-Clause |
| pydantic, pydantic-settings | Validation, settings | MIT |
| sqlalchemy, alembic | Database access, migrations | MIT |
| jinja2, python-multipart | Templates, form parsing | BSD-3-Clause, Apache-2.0 |
| argon2-cffi | Password hashing | MIT |
| httpx | MCP API client, tests | BSD-3-Clause |
| mcp | MCP Python SDK | MIT |
| htmx, cytoscape.js (vendored) | Browser interactivity, graph | to verify (htmx), MIT (cytoscape.js) |
| Dev: pytest, pytest-cov, playwright, pytest-playwright, ruff, pip-audit, detect-secrets | Tests and checks | to verify on install |
| Dev tool: gitleaks (standalone binary, not a Python package; run in CI and before each milestone) | Secret scan of the full Git history (REQ-NFR-12) | MIT |
| Dev: hypothesis | Property-based tests (REQ-ARG-6, REQ-CALC-1) | **MPL-2.0** |
| Dev: axe-core (through a Playwright helper) | Accessibility scan (REQ-NFR-17) | **MPL-2.0** |

MPL-2.0 is a file-level copyleft license. Both packages are used unmodified as development tools and are not shipped with the app. `tech.md` asks for a decision only for GPL/AGPL. The team accepted both as development-only tools; `tech.md` (dependency policy) records this rule.

---

## 8. Design findings and how they were resolved

These inconsistencies were found while designing, between the requirements, the steering and what can be built. Each one was resolved in the files listed.

1. **MCP accounts (D-10).** One configured user cannot add arguments for both sides and also read strengths of an open debate. Changed: `mcp-debate-graph/requirements.md` v1.1 (glossary, REQ-MCP-6, new REQ-MCP-14), `tech.md` (MCP server), `.kiro/specs/README.md`, `docs/traceability.md`.
2. **Steering class diagram (D-4).** It showed Team and Relation as separate classes. Changed: `steering/diagrams.md` now shows side, target and relation as attributes, as in section 2.
3. **Rate-limit storage (D-14).** The first draft stored client IP addresses in a `rate_limits` table, which `legal-privacy.md` does not allow (REQ-NFR-13). Changed to in-memory counters.
4. **New folders and files.** `scripts/`, `app/cli.py`, `Dockerfile` and this file were not in `structure.md`. Changed: `structure.md`.
5. **Undefined names.** `INTERNAL_ERROR` [500] and the setting `CONTACT_EMAIL` were used but not defined. Changed: `tech.md`, section 4.3.
6. **MPL-2.0 development tools (section 7).** Accepted as development-only tools. Changed: `tech.md` (dependency policy).
7. **Traceability.** The Design section and Tasks columns of `docs/traceability.md` are filled from the feature designs and section 10.
8. **DF-QuAD formula check, still to do before coding.** BR-12, BR-13 and the citation must be compared with the paper (Rago et al., KR 2016). The design does not depend on the exact formula (the engine interface stays the same), so this check is the first step of task T-3, not a design blocker. On 2026-12-17 the paper PDF could not be opened by automated tools; a team member checks it by hand and records the result in `docs/retrospective.md`.
9. **Client IP in logs.** Uvicorn's default access log starts every line with the client IP address, and behind the demo proxy (`--proxy-headers`) that is the student's real address. This contradicted `legal-privacy.md` and the claim that no IP is stored. Changed: Uvicorn access log disabled and replaced by the app's own request log (section 4.2); provider proxy logs handled in section 11 and D-15.

---

## 9. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Hebrew text in the Cytoscape canvas renders in the wrong direction or is cut | Graph hard to read | Spike in task T-11; short labels in the graph, full text in the side panel and in the list view (D-11) |
| HTMX does not swap 4xx responses by default | Validation errors not shown | Global `htmx:beforeSwap` handler that swaps error partials into the page's error region |
| `Secure` cookie over plain HTTP during the local demo | Login fails in some browsers | `COOKIE_SECURE=false` in the dev `.env.example`, documented in the README |
| SQLite lock waits during the demo | Slow or 503 responses | Short transactions, `busy_timeout`, load test REQ-NFR-3 |
| Formula in BR-13 differs from the paper | Wrong results | Paper check is the first step of T-3 (section 8, item 8) |
| AI-generated tests copy the implementation's output | Tests miss real faults | Expected values come from the hand-computed examples in the requirements (`testing.md`); reviewed in each task |
| Scope too large for the 4 Jan beta | Late milestone (2% per hour) | Should requirements are cut first; the waves below put the Must path first |
| Demo host loses the database file on redeploy | Demo data gone before the presentation | Persistent volume, backup before each deploy, `seed-demo` restores synthetic data (section 11) |
| Classmates who try the demo link enter real names and emails | Real personal data in a project that assumes synthetic data (`legal-privacy.md`) | Notice on the demo asks for invented details; demo database wiped right after the course (section 11) |
| Behind the host's proxy all users share one client IP | Registration limit blocks the whole class | Uvicorn trusts forwarded headers from the host proxy only (section 11) |
| Client IP addresses end up in logs (Uvicorn's default access log, or the hosting provider's proxy logs) | Personal data that `legal-privacy.md` does not allow | App access log disabled and replaced (section 4.2); provider chosen with short proxy-log retention and disclosed in the demo notice (section 11) |

---

## 10. Preliminary task plan

Tasks are detailed per feature in `tasks.md` in the next phase. Tasks in one wave do not depend on each other.

| Wave | Task | Depends on | Main requirements |
|---|---|---|---|
| 1 | T-1 Project skeleton: `uv`, Ruff, pytest, app factory, settings, error handler, body size middleware | none | NFR-5, NFR-20, NFR-29, NFR-30 |
| 1 | T-2 Schema and first Alembic migration, SQLite connection setup (pragmas, `BEGIN IMMEDIATE`) | none | section 2.2, NFR-6, NFR-28 |
| 1 | T-3 DF-QuAD engine in `domain/` with hand-computed and property tests; first step: check BR-12, BR-13 against the paper (section 8) | none | CALC-1 to 6, CALC-11 |
| 1 | T-4 Tree validation and relation rules in `domain/` | none | ARG-4, ARG-6, ARG-18 |
| 2 | T-5 Accounts: register, login, logout, sessions, CSRF, rate limits | T-1, T-2 | AUTH-*, NFR-7, 8, 24, 25, 26 |
| 2 | T-6 Base templates: RTL layout, error partial, empty and loading states | T-1 | NFR-15, 16, 18 |
| 3 | T-7 Debates: create, list, filter, assign, membership and visibility | T-5 | DEB-1 to 6, 13 to 17 |
| 4 | T-8 Arguments: add, edit, delete, limit, concurrency | T-4, T-7 | ARG-1 to 10, 18, 22, 23 |
| 4 | T-9 Weights and weight visibility | T-7 | ARG-11 to 14, 19 to 21 |
| 5 | T-10 Result service: preview, close transaction, stored snapshot | T-3, T-8, T-9 | DEB-7 to 12, CALC-7 to 9, 14 |
| 5 | T-11 Graph view: Cytoscape page and accessible list | T-8 | ARG-15 to 17, NFR-2, NFR-17 |
| 6 | T-12 Result screen and participant feedback | T-10 | CALC-10, 12, 13 |
| 6 | T-13 MCP server | T-8, T-10 | MCP-* |
| 7 | T-14 Quality gates: authorization matrix, performance and load tests, accessibility scan, secret scan, traceability and license scripts, CI | T-12 | NFR-1 to 4, 9 to 14, 17, 19, 21, 22, 27, 31 |
| 7 | T-15 README, seed demo data, wipe and backup commands | T-12 | NFR-14, 20, 23 |
| 7 | T-16 Demo deployment: `Dockerfile`, host, HTTPS, `/healthz`, proxy settings (section 11) | T-15 | NFR-20, NFR-24 |

The beta (4 Jan 2027) needs waves 1 to 6 for Must requirements. Wave 7 is completed by the final submission.


---

## 11. Deployment and operations

The UML deployment diagram is in `steering/diagrams.md`. There are two environments. The MCP server runs only in the local one.

| | Local (development, reviewers) | Demo (class link, 12 Jan 2027) |
|---|---|---|
| Start | `uv run alembic upgrade head`, `uv run uvicorn app.main:app` (README) | Docker image from `Dockerfile`: runs `alembic upgrade head`, then `uvicorn app.main:app --workers 1 --proxy-headers --forwarded-allow-ips=<host proxy> --no-access-log` |
| URL | `http://127.0.0.1:8000` | HTTPS address of the host |
| `APP_ENV` / `COOKIE_SECURE` | `dev` / `false` | `prod` / `true` |
| Database | `./debateboard.db` | SQLite file on a persistent volume |
| Data | `seed-demo` (synthetic) | `seed-demo` once after deploy (synthetic) |
| Secrets | `.env` (git-ignored) | Secret settings of the host, never in the image |

**D-15 Demo hosting.** Options: (a) one container on a hosting platform with a persistent volume and managed HTTPS; (b) a team laptop exposed through an HTTPS tunnel; (c) a university server. Chosen: (a), because the class link must work during the presentation without depending on one laptop, and HTTPS is needed for the `Secure` cookie (REQ-NFR-24). The provider is chosen in task T-16 by these criteria: free or student tier, persistent volume, HTTPS included, short retention of the provider's own request logs. Fallback: (b) if (a) is not working by 9 Jan 2027.

Operations:
- **One process.** `--workers 1` is required: the rate-limit counters are in memory (D-14) and SQLite has one writer (section 5).
- **Client IP behind the proxy.** On the demo host every request arrives from the host's proxy. Uvicorn trusts `X-Forwarded-For` only from that proxy, so the registration limit (REQ-AUTH-11) counts real clients and the class is not blocked together.
- **Health check.** `GET /healthz` (no session) returns 200 when `SELECT 1` succeeds and 503 otherwise; the host uses it to restart the container.
- **Logs.** Written to standard output and kept by the host. Same rules as section 4.2: no client IP, bodies, cookies or passwords. The host's own proxy may still log client IP addresses outside the application's control; this is why short log retention is a selection criterion (D-15) and the demo notice mentions it.
- **Backup and restore.** `uv run python -m app.cli backup <file>` copies the database with SQLite's online backup API. Run it before every deploy and on the morning of the presentation. To restore, stop the app and replace the file.
- **Reset.** `uv run python -m app.cli wipe-data --yes` (REQ-NFR-23), then `seed-demo`. `seed-demo` refuses to run if the database already has users.
- **Privacy on the demo.** On the demo host the registration notice also asks users to enter an invented name and email, and states that the hosting provider may keep visitors' IP addresses in its logs for a limited time. The demo database is wiped right after the course (REQ-NFR-23).

## 12. Change log

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-17 | Draft for team review. |
| 1.0 | 2026-12-17 | Review against the course guidelines. Resolved the design findings (section 8); rate limits moved to memory (D-14); CSRF token removed from `sessions` (double-submit needs no server state); `last_seen_at` throttled; class diagram (2.4); deployment and operations (section 11, D-15); task T-16; new risks. |
| 1.2 | 2026-12-17 | Review fixes: request log shown in the component diagram; `last_seen_at` updated on every request (a 30-second throttle could end a session up to 30 seconds early, against REQ-AUTH-8); gitleaks added to the dependencies; `LIMIT_REACHED` checked before the insert (`argument-graph/design.md`); hook files located (`non-functional/design.md`). |
| 1.1 | 2026-12-17 | Client IP removed from logs: Uvicorn access log disabled and replaced by the app's request log (section 4.2); provider log retention as a hosting criterion and in the demo notice (section 11); new finding (section 8, item 9) and risk. |
