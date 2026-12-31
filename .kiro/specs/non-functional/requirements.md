# Requirements Document: Non-Functional

Version 1.0 | Conventions and the master list of assumptions: `.kiro/specs/README.md`.

## Introduction
This spec sets measurable targets for qualities that apply to all features: performance, correctness and reliability, security, privacy, usability and accessibility, and maintainability. Detailed security and style conventions are in `tech.md`, privacy rules in `legal-privacy.md`, UI rules in `ui.md`. These requirements turn them into checkable targets. In the design and task phases this spec is implemented mainly as tests, CI checks and scripts.

## Glossary
- **Reference machine:** a standard laptop with 4 cores and 8 GB RAM (A-11).
- **Mutating request:** a request that creates, changes or deletes data.
- **Standard error shape:** `{ "error": { "code": "...", "message": "..." } }` (`tech.md`).
- **Error precedence:** the order in `tech.md` (Architecture rules) that decides which error is returned when several apply.
- **Personal data:** the data listed in `legal-privacy.md` (Personal data).
- **Synthetic data:** invented names, emails and debates that do not describe real people.
- **Must requirement:** a requirement with priority Must in any spec.

## Assumptions used in this spec
- A-11: Performance figures refer to the reference machine.
- A-14: A debate holds at most 200 arguments.
- A-16: A request body larger than 100 KB is rejected.

## Requirements

### Group 1: Performance
**User Story:** As a Facilitator using the system in class, I want pages and results to appear quickly, so that the debate is not interrupted.

#### REQ-NFR-1 Result calculation time (Must)
THE system SHALL calculate the result of a debate with 200 arguments in under 1 second on the reference machine.
Traces: product.md (Success criteria)
Acceptance criteria: a generated 200-argument debate, in a deep shape and in a wide shape, is calculated 10 times each; the slowest run is under 1 second.

#### REQ-NFR-2 Graph rendering time (Must)
THE system SHALL render the graph of a debate with 100 arguments in under 2 seconds from the page request until all nodes are displayed.
Traces: product.md (Success criteria)
Acceptance criteria: measured in the end-to-end test with a 100-argument debate.

#### REQ-NFR-3 Page response time (Should)
WHILE up to 20 users use the system at the same time, THE system SHALL answer 95% of page and API requests, excluding result calculation and closing, in under 500 ms.
Traces: A-11 (team target for classroom use)
Acceptance criteria: a load script with 20 concurrent users against a 100-argument debate shows a 95th percentile under 500 ms.

### Group 2: Correctness and reliability
**User Story:** As a user, I want the system to give consistent results and safe error responses, so that I can trust it.

#### REQ-NFR-4 Reproducible results (Must)
THE system SHALL give the same numeric result, within 1e-9, for the same debate input on every run and on every supported operating system.
Traces: product.md (Success criteria); BR-17
Acceptance criteria: the hand-computed examples of `dfquad-result` pass on Windows and on Linux.

#### REQ-NFR-5 Invalid input never causes a server error (Must)
IF a request contains invalid, missing, oversized or unexpected input, THEN THE system SHALL answer with a 4xx status and the standard error shape, and never with a 5xx status or a stack trace.
Traces: tech.md (Architecture rules)
Acceptance criteria: a test sends to every write endpoint an empty body, wrong types, unknown fields, a 1 MB text and Unicode edge cases; no response is 5xx.

#### REQ-NFR-29 Oversized request (Should)
IF a request body is larger than 100 KB, THEN THE system SHALL reject it without processing it and return `PAYLOAD_TOO_LARGE` [413].
Traces: A-16; tech.md (Security)
Acceptance criteria: a 101 KB body returns 413 and changes nothing; a 99 KB body is processed normally.

#### REQ-NFR-30 Error precedence (Must)
IF one request breaks several rules, THEN THE system SHALL return only the first applicable error in the precedence order defined in `tech.md`.
Traces: tech.md (Architecture rules)
Acceptance criteria: a member Participant who sends an invalid weight for a closed debate receives `VALIDATION_ERROR` [422]; a non-member who sends a valid weight for a closed debate receives `NOT_FOUND` [404]; a member Participant who sends a valid weight for a closed debate receives `FORBIDDEN` [403].

#### REQ-NFR-6 Consistent writes (Must)
IF a write operation fails part-way, THEN THE system SHALL leave the stored data as it was before the operation.
Traces: BR-5, BR-19
Acceptance criteria: closing a debate with a forced failure after the result is calculated leaves the debate `OPEN` with no stored result.

#### REQ-NFR-28 Database unavailable (Must)
IF the database cannot be reached or is locked longer than 5 seconds, THEN THE system SHALL answer with `SERVICE_UNAVAILABLE` [503] in the standard error shape (or an error page for HTML requests), change no data, and show no stack trace.
Traces: tech.md (Architecture rules)
Acceptance criteria: with the database file made unreadable, an API request returns 503 with the standard error shape and a page request shows the error page; neither contains a stack trace.

### Group 3: Security
**User Story:** As a user, I want my account and my debates to be protected, so that nobody can read or change them in my name.

#### REQ-NFR-7 Password storage (Must)
THE system SHALL store passwords only as argon2id hashes, or bcrypt hashes with cost >= 12.
Traces: tech.md (Security)
Acceptance criteria: after registration, the stored password value is an argon2id (or bcrypt cost >= 12) hash and differs from the password.

#### REQ-NFR-26 No secrets in logs (Must)
THE system SHALL NOT write passwords, session tokens or full request bodies to any log.
Traces: tech.md (Security)
Acceptance criteria: a test registers a user, logs in and adds an argument, then searches the captured log output for the password, the session cookie value and the argument text; none is found.

#### REQ-NFR-8 Session cookie flags (Must)
THE system SHALL send the session cookie with the `HttpOnly` and `SameSite=Lax` attributes.
Traces: tech.md (Security)
Acceptance criteria: an integration test reads the `Set-Cookie` header after login and finds both attributes.

#### REQ-NFR-24 Secure cookie over HTTPS (Should)
WHERE the application is served over HTTPS, THE system SHALL also send the session cookie with the `Secure` attribute.
Traces: tech.md (Security)
Acceptance criteria: with the HTTPS setting enabled, the `Set-Cookie` header contains `Secure`.

#### REQ-NFR-25 CSRF protection (Must)
IF a state-changing request, including an HTMX request, lacks a valid CSRF token, THEN THE system SHALL reject it with `CSRF_INVALID` [403] and change nothing.
Traces: tech.md (Security)
Acceptance criteria: a POST without a token and a POST with a wrong token are both rejected with 403 and no data change.

#### REQ-NFR-9 Authorization on every request (Must)
THE system SHALL check the user's role and membership on the server for every request that reads or changes debate data.
Traces: BR-1 to BR-6; tech.md (Security)
Acceptance criteria: an authorization test matrix runs every endpoint as an anonymous user, a non-member Participant, a member Participant, a non-member Facilitator and the owner, and every outcome matches the requirements (401, 404, 403 or success).

#### REQ-NFR-10 Safe rendering of user text (Must)
THE system SHALL display user-written text (names, titles, claims, arguments) as text and never as HTML or script.
Traces: tech.md (Security)
Acceptance criteria: an argument containing `<script>alert(1)</script>` appears literally on every page that shows it and no script runs.

#### REQ-NFR-11 No SQL built from user input (Must)
THE system SHALL run only parameterized database statements.
Traces: tech.md (Security)
Acceptance criteria: an input containing `' OR 1=1 --` in every text field is stored and shown literally and does not change query results.

#### REQ-NFR-12 No secrets in the repository (Must)
THE repository SHALL contain no credentials, tokens or personal data, and SHALL contain a `.env.example` file with placeholders only.
Traces: legal-privacy.md (Secrets)
Acceptance criteria: a secret scan of the repository history before each milestone finds nothing.

### Group 4: Privacy
**User Story:** As a participant, I want the system to keep only the data it needs, so that my personal information is not exposed or tracked.

#### REQ-NFR-13 Minimal personal data (Must)
THE system SHALL store only display name, email, password hash, role, team membership and argument text as personal data.
Traces: legal-privacy.md (Personal data)
Acceptance criteria: the database schema contains no other personal-data column.

#### REQ-NFR-27 No tracking (Must)
THE system SHALL load no analytics, tracking or other third-party script.
Traces: legal-privacy.md (Personal data); tech.md (vendored libraries, no CDN)
Acceptance criteria: an end-to-end test records all network requests of the main pages; every request goes to the application's own host.

#### REQ-NFR-14 Synthetic data only (Must)
THE repository, tests, demo and slides SHALL use only synthetic names, emails and debates.
Traces: legal-privacy.md (Retention)
Acceptance criteria: seed and test data are generated or invented; reviewed before each milestone.

#### REQ-NFR-23 Data retention (Should)
THE system SHALL provide a documented command that deletes all accounts and debates, and the README SHALL state that data is kept until the end of the course semester and then deleted with that command.
Traces: legal-privacy.md (Retention)
Acceptance criteria: the README states the policy; running the documented command leaves all data tables empty.

### Group 5: Usability and accessibility
**User Story:** As a Hebrew-speaking user, possibly using a keyboard or a screen reader or a phone, I want an interface I can read and operate, so that I can take part in the debate.

#### REQ-NFR-15 Hebrew and right-to-left (Must)
THE system SHALL show the user interface in Hebrew with right-to-left layout.
Traces: product.md (Assumptions); ui.md
Acceptance criteria: every page has `dir="rtl"` and `lang="he"`; screens are checked visually for mirrored layout.

#### REQ-NFR-16 Responsive layout (Should)
THE system SHALL remain usable at 1280 px and at 360 px screen width without horizontal scrolling of the page, except inside the graph area.
Traces: ui.md
Acceptance criteria: end-to-end tests at both widths check that there is no page-level horizontal scroll and that the main actions are reachable.

#### REQ-NFR-17 Contrast and keyboard access (Must)
THE system SHALL give text a contrast ratio of at least 4.5:1, make every interactive element reachable and operable by keyboard, and give every form field and button an accessible name.
Traces: ui.md
Acceptance criteria: an automated accessibility scan (axe) of the main pages reports no contrast, name or keyboard violations.

#### REQ-NFR-18 Clear states (Should)
THE system SHALL show distinct empty, loading and error states on every page that loads data.
Traces: ui.md
Acceptance criteria: each state is visible in the end-to-end tests of the debate list and the debate page.

### Group 6: Maintainability and delivery
**User Story:** As a team member or a course reviewer, I want the project to be traceable, testable and easy to set up, so that I can verify that it does what the specifications say.

#### REQ-NFR-19 Test coverage of requirements (Must)
THE project SHALL have, for every Must requirement, at least one automated test whose name contains the requirement ID, and SHALL reach at least 95% line coverage in the `domain/` package and at least 80% in the whole project.
Traces: testing.md
Acceptance criteria: a script lists requirement IDs without a test and the list is empty before the beta; coverage is reported by `pytest --cov`.

#### REQ-NFR-31 Traceability record (Must)
THE project SHALL keep `docs/traceability.md` with one row per requirement linking it to its business rules, design section, tasks and tests.
Traces: course guidelines (Requirements: linked to design, tasks and tests); structure.md
Acceptance criteria: a script compares the requirement IDs in `.kiro/specs/*/requirements.md` with the rows of `docs/traceability.md` and reports no missing ID; before the beta every Must row has a test.

#### REQ-NFR-20 Reproducible setup (Must)
THE system SHALL run from a clean clone using only the commands documented in the README (`uv sync`, `uv run alembic upgrade head`, `uv run uvicorn app.main:app`, `uv run pytest`) plus copying `.env.example`, and the end-to-end tests SHALL need only the additional documented `uv run playwright install chromium` step.
Traces: tech.md (Workflow)
Acceptance criteria: a team member who did not write the README follows it on a clean machine and reaches a running app and passing tests.

#### REQ-NFR-21 Supported platforms (Should)
THE system SHALL run on Windows 10 or later and Ubuntu 22.04, and SHALL display correctly in the current versions of Chrome, Firefox and Edge.
Traces: tech.md (Workflow: reproducible setup); REQ-NFR-4
Acceptance criteria: the test suite passes on both operating systems (the second in CI or a container); the demo flow is checked in the three browsers.

#### REQ-NFR-22 Dependency and license record (Must)
THE repository SHALL list every third-party dependency, including the vendored HTMX and Cytoscape.js, with name, version and license in `THIRD_PARTY.md`, and SHALL contain the MIT license text.
Traces: legal-privacy.md (Intellectual property); tech.md (Dependency policy)
Acceptance criteria: a script compares `uv.lock` and `app/static/vendor/` with `THIRD_PARTY.md` and reports no missing entry.
