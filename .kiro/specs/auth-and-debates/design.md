# Design: Accounts and Debates

Version 1.0 | Date: 2026-12-17 | Requirements: `auth-and-debates/requirements.md` v1.0
Shared architecture, data model, error precedence, security mechanisms and transactions: `.kiro/specs/system-design.md`. This document adds only what is specific to accounts and debates.

## 1. Overview

This feature covers registration, login, sessions and the debate lifecycle: create, assign participants, list, view and close. It covers REQ-AUTH-1 to REQ-AUTH-11 and REQ-DEB-1 to REQ-DEB-17. Closing calls the result service designed in `dfquad-result/design.md`.

## 2. Components

| Module | Responsibility | Requirements |
|---|---|---|
| `app/web/api/auth.py` | `/api/csrf`, `/api/auth/*`, `/api/me` | AUTH-1 to 11 |
| `app/web/pages/auth.py` | `/register`, `/login`, `/logout` pages and form posts | AUTH-1 to 9 |
| `app/web/security.py` | `current_user`, `csrf_check` and `rate_limit` dependencies, HTML redirect versus API 401 | AUTH-6, AUTH-9, AUTH-11, NFR-25 |
| `app/web/api/debates.py`, `app/web/pages/debates.py` | Debate list, create, assign, close (API and HTML) | DEB-1 to 17 |
| `app/services/auth_service.py` | Register, login, logout, authenticate | AUTH-1 to 10 |
| `app/services/rate_limiter.py` | Login lock per email, registration limit per IP, counters in memory (system design D-14) | AUTH-6, AUTH-11 |
| `app/services/debate_service.py` | Create, list, assign, close | DEB-1 to 17 |
| `app/services/access.py` | `load_for_member` (system design 1.3) | DEB-6, DEB-16 |
| `app/repositories/users.py`, `sessions.py`, `debates.py`, `memberships.py` | Database access | |
| `app/templates/auth/*.html`, `app/templates/debates/*.html` | Pages and partials | AUTH-3, DEB-5, DEB-8, DEB-11 |

## 3. Interfaces

### 3.1 HTML routes

| Route | Page or action | Who |
|---|---|---|
| `GET /register`, `POST /register` | Registration form with privacy notice | Visitor |
| `GET /login`, `POST /login` | Login form | Visitor |
| `POST /logout` | Log out, redirect to `/login` | User |
| `GET /debates?status=` | Debate list with filter | User |
| `GET /debates/new`, `POST /debates` | Create form | Facilitator |
| `GET /debates/{id}` | Debate page (graph, see `argument-graph/design.md`) | Member |
| `POST /debates/{id}/members` | Assign form (owner only, HTMX partial) | Owner |
| `POST /debates/{id}/close` | Close after confirmation | Owner |

An unauthenticated HTML request is redirected with 303 to `/login?next=<path>`. `next` is accepted only if it is a relative path that starts with `/` and not `//`, to prevent open redirects (REQ-AUTH-9).

### 3.2 JSON API

| Endpoint | Request body | Success | Requirements |
|---|---|---|---|
| `GET /api/csrf` | none | 200 `{ "csrf_token": "..." }` and cookie `db_csrf` | NFR-25 |
| `POST /api/auth/register` | `{ "display_name", "email", "password", "role", "privacy_accepted" }` | 201 `{ "id", "display_name", "email", "role" }` | AUTH-1, 2, 10, 11 |
| `POST /api/auth/login` | `{ "email", "password" }` | 200 user object, cookies `db_session` and a new `db_csrf` | AUTH-4, 5, 6, 10 |
| `POST /api/auth/logout` | none | 204, session cookie cleared | AUTH-7 |
| `GET /api/me` | none | 200 user object | AUTH-4, 9 |
| `POST /api/debates` | `{ "title", "claim" }` | 201 `{ "id", "title", "status": "OPEN", "claim": { "id", "text" } }` | DEB-1, 2, 13 |
| `GET /api/debates?status=OPEN` | none | 200 `[{ "id", "title", "status", "created_at", "my_role" }]` newest first | DEB-5, 17 |
| `POST /api/debates/{id}/members` | `{ "email", "side": "PRO" }` | 201 `{ "user_id", "display_name", "side" }` | DEB-3, 4, 14, 15 |
| `POST /api/debates/{id}/close` | none | 200 stored result (format in `dfquad-result/design.md`) | DEB-7, 9, 10, 12, 15 |

### 3.3 Input schemas (Pydantic, `extra="forbid"`)

| Field | Rule | Requirement |
|---|---|---|
| `display_name` | Trimmed, 1 to 50 characters | AUTH-2, A-10 |
| `email` | Trimmed, lower case, at most 254 characters, matches `local@domain.tld` without spaces | AUTH-2, AUTH-10, A-13 |
| `password` | 8 to 128 characters. The upper limit bounds hashing cost. | AUTH-2, A-2 |
| `role` | `FACILITATOR` or `PARTICIPANT` | AUTH-2, BR-1 |
| `privacy_accepted` | Must be `true` | AUTH-2, AUTH-3 |
| `title` | Trimmed, 1 to 100 characters | DEB-2, A-10 |
| `claim` | Trimmed, 1 to 500 characters | DEB-2, A-10 |
| `side` | `PRO` or `CON` | DEB-3 |

For `VALIDATION_ERROR` the JSON `message` names every invalid field, for example `"Invalid fields: email, password"`. The HTML form shows one message next to each invalid field (REQ-AUTH-2). An email that is already registered is reported the same way, on the `email` field.

### 3.4 Service interfaces

```python
class AuthService:
    def register(self, cmd: RegisterCommand, client_ip: str) -> UserView: ...
    def login(self, email: str, password: str) -> LoginResult: ...      # user, session token, csrf token
    def logout(self, session_token: str) -> None: ...
    def authenticate(self, session_token: str | None) -> User | None: ...  # checks idle timeout, updates last_seen_at

class DebateService:
    def create(self, user: User, title: str, claim: str) -> DebateView: ...
    def list_for(self, user: User, status: DebateStatus | None) -> list[DebateSummary]: ...
    def assign(self, user: User, debate_id: int, email: str, side: Side) -> MembershipView: ...
    def close(self, user: User, debate_id: int) -> StoredResult: ...
```

## 4. Behavior details

### 4.1 Registration and login
- Email is normalized (trim, lower case) before every lookup and store (REQ-AUTH-10).
- Passwords are hashed with argon2id. If the email is unknown at login, a fixed dummy hash is verified anyway, so both failure cases take similar time and return the same `INVALID_CREDENTIALS` [401] response (REQ-AUTH-5).
- Registration limit (REQ-AUTH-11): key `register:<client ip>`, fixed window of 15 minutes from the first request in the window, every registration request counts. Request 11 and later in the window get `TOO_MANY_ATTEMPTS` [429]. The client IP is the peer address seen by Uvicorn. On the demo host the app runs behind the host's HTTPS proxy, so Uvicorn trusts `X-Forwarded-For` from that proxy only; otherwise all users would share the proxy's address (system design section 11).
- Login lock (REQ-AUTH-6): key `login:<email>`. A failed attempt increments the count, starting a new 15-minute window if the previous one has expired. The 5th failure in the window sets `locked_until = now + 15 min`. While locked, every attempt returns 429 without checking the password and does not extend the lock. A successful login deletes the key. The lock check runs in the `rate_limit` dependency before body validation, reading `email` from the raw body, so a locked email gets 429 even when the rest of the body is invalid (REQ-NFR-30). Failures are recorded by `AuthService.login`. Counters live in memory and are lost on restart (system design D-14).
- Login creates a `sessions` row and rotates the CSRF token. Logout deletes the row and clears the cookie (REQ-AUTH-7).
- `authenticate`: if no row exists for the token hash, or `now - last_seen_at >= 60 min`, the row is deleted and the request is unauthenticated (REQ-AUTH-8). Otherwise `last_seen_at = now` on every request, so the idle time is exact (system design 4.2).

### 4.2 Privacy notice
The registration template shows the four items of REQ-AUTH-3 in Hebrew: stored data (name, email, role, team, argument text), who sees it (the debate's facilitator and participants), retention (until the end of the course semester, then deleted) and the contact email. The contact email comes from setting `CONTACT_EMAIL` and is the same address that the README publishes (A-12). The form cannot be submitted without the checkbox, and the server checks it again.

### 4.3 Debates
- `create` inserts the debate and its claim node (`kind = CLAIM`, `base_weight = 0.5`) in one transaction. Teams are the fixed sides Pro and Con (system design D-4) (REQ-DEB-1).
- `list_for` returns debates where the user is the owner or has a membership, ordered by `created_at` then `id`, newest first, optionally filtered by status (REQ-DEB-5, REQ-DEB-17).
- `assign` check order: member (404) -> owner (403, REQ-DEB-15) -> `OPEN` (409, REQ-DEB-10) -> email belongs to a Participant (`USER_NOT_FOUND`, REQ-DEB-4) -> not yet a member (`ALREADY_MEMBER`, REQ-DEB-14). `tech.md` lists `ALREADY_MEMBER` before `USER_NOT_FOUND`, but the two cannot both apply to one request (a missing user cannot already be a member), so the user is looked up first and the returned code is the same as with the `tech.md` order.
- Non-members get exactly the same 404 status and body as a request for a debate id that does not exist (REQ-DEB-16).
- The closed debate page is rendered from the same template with all edit controls left out when `status = CLOSED` (REQ-DEB-11).

### 4.4 Closing
The owner clicks "Close debate". A native `<dialog>` states in Hebrew that closing cannot be undone and that the result becomes visible to the participants. Only "Confirm" sends the request. "Cancel" sends nothing (REQ-DEB-8).

`close` runs in one `BEGIN IMMEDIATE` transaction: check member, owner and `OPEN` -> load all nodes -> `ResultService.build_snapshot(nodes)` -> insert `results` and `result_nodes` -> set `status = CLOSED`, `closed_at = now` -> commit (REQ-DEB-7). Any exception rolls back, so the debate stays `OPEN` with no result (REQ-DEB-9). Because the write lock is held from the start, a concurrent add either completes before the close or sees `CLOSED` (REQ-DEB-12, system design section 5).

```mermaid
sequenceDiagram
  actor F as Owner
  participant B as Browser
  participant W as web/debates
  participant S as DebateService
  participant R as ResultService
  participant D as SQLite
  F->>B: Click Close debate
  B->>F: Dialog - irreversible, result becomes visible
  F->>B: Confirm
  B->>W: POST /debates/7/close with CSRF header
  W->>S: close(user, 7)
  S->>D: BEGIN IMMEDIATE
  S->>D: load debate and membership
  alt not a member
    S-->>W: NOT_FOUND 404
  else member but not owner
    S-->>W: FORBIDDEN 403
  else already CLOSED
    S-->>W: DEBATE_CLOSED 409
  else OPEN and owner
    S->>D: load nodes
    S->>R: build_snapshot(nodes)
    R-->>S: snapshot
    S->>D: INSERT results and result_nodes
    S->>D: UPDATE debates SET status CLOSED
    S->>D: COMMIT
    S-->>W: stored result
  end
  W-->>B: result page, or error partial
  Note over S,D: Any exception before COMMIT means ROLLBACK and the debate stays OPEN
```

### 4.5 Login sequence

```mermaid
sequenceDiagram
  actor U as User
  participant W as web/auth
  participant L as RateLimiter (memory)
  participant A as AuthService
  participant D as SQLite
  U->>W: POST /api/auth/login with email and password
  W->>L: rate_limit dependency - lock check for email read from raw body
  alt locked
    L-->>W: locked
    W-->>U: TOO_MANY_ATTEMPTS 429
  else not locked
    W->>W: CSRF check, then body validation (422)
    W->>A: login(email, password)
    A->>D: find user by normalized email
    A->>A: verify argon2id hash, or dummy hash if no user
    alt wrong email or password
      A->>L: record failure, lock on 5th failure
      A-->>W: INVALID_CREDENTIALS 401
    else correct
      A->>L: clear failures
      A->>D: INSERT session with token hash
      A-->>W: user, session token
      W-->>U: 200 with cookie db_session and a new db_csrf cookie
    end
  end
```

## 5. State models

### 5.1 Debate

```mermaid
stateDiagram-v2
  [*] --> OPEN : create - REQ-DEB-1
  OPEN --> OPEN : assign, arguments, weights, preview
  OPEN --> OPEN : close failed and rolled back - REQ-DEB-9
  OPEN --> CLOSED : close confirmed and result stored - REQ-DEB-7
  CLOSED --> CLOSED : view only, every write gets 409 - REQ-DEB-10
  CLOSED --> [*] : wiped at end of semester - REQ-NFR-23
```

### 5.2 Login state of one email

```mermaid
stateDiagram-v2
  [*] --> LoggedOut
  LoggedOut --> LoggedIn : correct password
  LoggedOut --> Locked : 5th failure within 15 min
  Locked --> LoggedOut : 15 min passed
  LoggedIn --> LoggedIn : request within 60 min
  LoggedIn --> LoggedOut : logout, or 60 min without a request
```

## 6. Error mapping

| Condition | Code [status] | Requirement |
|---|---|---|
| Invalid registration field, or email already registered | `VALIDATION_ERROR` [422] | AUTH-2 |
| More than 10 registrations from one IP in 15 min | `TOO_MANY_ATTEMPTS` [429] | AUTH-11 |
| Wrong email or password | `INVALID_CREDENTIALS` [401] | AUTH-5 |
| Email locked after 5 failures | `TOO_MANY_ATTEMPTS` [429] | AUTH-6 |
| No valid session (API) | `UNAUTHENTICATED` [401] | AUTH-7, 8, 9 |
| Invalid title or claim | `VALIDATION_ERROR` [422] | DEB-2 |
| Participant creates a debate | `FORBIDDEN` [403] | DEB-13 |
| Debate missing, or caller not a member | `NOT_FOUND` [404] | DEB-16 |
| Member who is not the owner assigns or closes | `FORBIDDEN` [403] | DEB-15 |
| Write on a closed debate, including a second close | `DEBATE_CLOSED` [409] | DEB-10 |
| Email is not a registered Participant | `USER_NOT_FOUND` [404] | DEB-4 |
| Participant already in a team of this debate | `ALREADY_MEMBER` [409] | DEB-14 |
| Calculation or storing fails during close | `INTERNAL_ERROR` [500], no stack trace, debate stays open | DEB-9 |

`INTERNAL_ERROR` [500] is defined in `tech.md`.

## 7. Test strategy

| Requirements | Level | Approach |
|---|---|---|
| AUTH-1, 2, 10 | Integration (API) | One test per invalid field, a two-field case, case-insensitive email |
| AUTH-3 | Integration (HTML) | Registration page contains the four items |
| AUTH-4, 5, 7 | Integration | Login, same response for unknown email and wrong password, old cookie after logout |
| AUTH-6, 8, 11 | Integration with `FakeClock` | Lock on the 6th attempt with the correct password, unlock after 15 min; 59 versus 60 min idle; 11th registration |
| AUTH-9 | Integration | Every protected route without a session, generated from the app's route table |
| DEB-1, 2, 13, 3, 4, 14, 15 | Integration | Create and assign, each failure condition separately, membership rows unchanged |
| DEB-5, 17 | Integration | Two users, open and closed debates, order and filter |
| DEB-6, 16 | Integration | Covered by the authorization matrix (non-functional design); non-member response equals non-existing id response |
| DEB-7, 9 | Integration | Close stores the result; engine replaced by one that raises leaves the debate `OPEN` with no result |
| DEB-12 | Integration (threads) | Add and close in parallel 50 times on a file-based SQLite; stored result equals a fresh calculation |
| DEB-8, 11 | End-to-end (Playwright) | Cancel keeps the debate open; closed page has no edit controls |

Test names contain the requirement ID, for example `test_req_deb_9_close_failure_keeps_debate_open` (`testing.md`).

## 8. Resolved items

1. `INTERNAL_ERROR` [500] was added to `tech.md` (used by REQ-DEB-9 and by the generic handler for unexpected exceptions).
2. `CONTACT_EMAIL` was added to the configuration table in `system-design.md` section 4.3.