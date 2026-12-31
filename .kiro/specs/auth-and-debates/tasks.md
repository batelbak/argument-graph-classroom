# Tasks: Accounts and Debates

Version 1.0 (beta, 2026-12-31). Task IDs follow `system-design.md` section 10. Status: `[x]` done and tested, `[ ]` open.

- [x] 1. T-1 Project skeleton
  - `pyproject.toml` with uv, Ruff, pytest; app factory `app/main.py`; settings `app/config.py`; error handler `app/web/errors.py`; body size middleware `app/web/middleware.py`
  - _Requirements: REQ-NFR-5, REQ-NFR-29, REQ-NFR-30_
- [x] 2. T-2 Schema and migration
  - Tables and constraints of `system-design.md` 2.2 in `app/db.py`; Alembic revision `0001`; `BEGIN IMMEDIATE` for writes; `foreign_keys` and `busy_timeout` pragmas
  - _Requirements: REQ-NFR-6, REQ-NFR-28_
- [x] 3. T-5 Accounts
  - [x] 3.1 Register with privacy notice, email normalized, argon2id hash (REQ-AUTH-1, 2, 3, 10)
  - [x] 3.2 Login, logout, server-side sessions, 60-minute idle timeout (REQ-AUTH-4, 5, 7, 8, 9)
  - [x] 3.3 In-memory rate limits for login per email and registration per client (REQ-AUTH-6, 11)
  - [x] 3.4 Double-submit CSRF for API and forms (REQ-NFR-25)
- [x] 4. T-6 Base templates: Hebrew RTL layout, error page, empty states
  - _Requirements: REQ-NFR-15, REQ-NFR-18_
  - [ ] 4.1 Loading states (only needed once HTMX partial updates are used)
- [x] 5. T-7 Debates: create, list and filter, assign, membership and visibility
  - _Requirements: REQ-DEB-1 to 6, REQ-DEB-13 to 17_
- [x] 6. T-10 Close in one transaction, confirmation dialog, read-only after close
  - _Requirements: REQ-DEB-7 to 12_
  - [ ] 6.1 Run the concurrent add-and-close test 50 times on CI (now once per run)
- [x] 7. T-15 Seed, wipe and backup commands (`app/cli.py`)
  - _Requirements: REQ-NFR-14, REQ-NFR-23_