# Requirements Document: Accounts and Debates

Version 1.0 | Conventions and the master list of assumptions: `.kiro/specs/README.md`.

## Introduction

This spec covers user accounts (registration, login, sessions) and the debate lifecycle (create, assign participants, view, close). It covers proposal scope items 1 (registration and login), 2 (create debate, teams, assignment) and 7 (close and browse). Business rules come from `domain-rules.md` (BR-n), security conventions from `tech.md` and privacy rules from `legal-privacy.md`.

Out of scope: password reset, social login, admin role, removing or moving a participant (A-8).

## Glossary

- **Visitor:** a person who is not logged in.
- **User:** a registered account with exactly one role, Facilitator or Participant (BR-1).
- **Session:** the logged-in state of a user, carried by a session cookie.
- **Protected route:** any page or API endpoint except registration, login and static files.
- **Debate:** one discussion with one central claim and two teams, Pro and Con (BR-3), in state `OPEN` or `CLOSED` (BR-5).
- **Owner:** the Facilitator who created the debate (BR-2).
- **Assigned Participant:** a Participant added to the Pro or Con team of a debate (BR-4).
- **Member:** the owner or an assigned Participant of the debate.
- **Result:** the winner, the claim strength and every node's strength, computed by DF-QuAD (see `dfquad-result`).
- **Mutating request:** a request that creates, changes or deletes an argument, relation, weight or membership, or closes the debate.

## Assumptions used in this spec

- A-1: The role is chosen at registration; no admin role.
- A-2: Password at least 8 characters; session idle timeout 60 minutes; login blocked for 15 minutes after 5 consecutive failures within 15 minutes for the same email (accepted risk: a third party can block a user's login).
- A-5: Non-members get `NOT_FOUND` [404], so a debate's existence is not revealed.
- A-8: Removing or moving a participant is not supported.
- A-10: Title 1 to 100, central claim 1 to 500, display name 1 to 50 characters, after trimming.
- A-12: The registration notice gives the team email from the README as contact.
- A-13: Emails are compared without regard to letter case and surrounding spaces.
- A-15: At most 10 registration requests per IP address per 15 minutes.
- Error precedence for requests that break several rules: `tech.md`, Architecture rules.

## Requirements

### Group 1: Registration

**User Story:** As a visitor, I want to register with a role, so that I can run or join debates.

#### REQ-AUTH-1 Register (Must)

WHEN a visitor submits the registration form with a display name, an email, a password, a role (Facilitator or Participant) and the privacy notice accepted, THE system SHALL create an account that has exactly that one role.

Traces: BR-1; scope 1

Acceptance criteria:

- A valid registration creates one account and the user can then log in.
- The stored password is a hash, never the plain text.
- The account has exactly one role.

#### REQ-AUTH-2 Reject invalid registration (Must)

IF a registration has an invalid field (display name empty or longer than 50 characters, email malformed or already registered, password shorter than 8 characters, role other than Facilitator or Participant, or privacy notice not accepted), THEN THE system SHALL create no account and return `VALIDATION_ERROR` [422] with a message naming each invalid field.

Traces: BR-1; A-2, A-10; scope 1

Acceptance criteria: each of the six conditions, tested separately, creates no account and returns a message for that field; a form with two invalid fields names both.

#### REQ-AUTH-10 Email is case-insensitive (Must)

THE system SHALL store and compare emails trimmed and in lower case.

Traces: A-13

Acceptance criteria: after `Dana@Example.com` registers, a registration with ` dana@example.com ` is rejected as already registered, and login with `DANA@EXAMPLE.COM` succeeds.

#### REQ-AUTH-11 Throttle registration (Should)

IF more than 10 registration requests come from the same IP address within 15 minutes, THEN THE system SHALL reject further registration requests from that address for the rest of that period with `TOO_MANY_ATTEMPTS` [429].

Traces: tech.md (Security: rate-limit registration); A-15

Acceptance criteria: the 11th request within 15 minutes returns 429 and creates no account; after the period a valid registration succeeds.

#### REQ-AUTH-3 Privacy notice (Must)

THE system SHALL display on the registration page a notice stating which data is stored, who can see it (the debate's facilitator and participants), that data is kept until the end of the course semester and then deleted, and the team contact email.

Traces: legal-privacy.md (Personal data, Retention); A-12

Acceptance criteria: the four items appear in the registration page text.

### Group 2: Login and sessions

**User Story:** As a registered user, I want to log in and out securely, so that only I can act in my name.

#### REQ-AUTH-4 Log in (Must)

WHEN a registered user submits the correct email and password, THE system SHALL start a session and show the user's debate list.

Traces: scope 1

Acceptance criteria: after login, a request to a protected route succeeds without logging in again.

#### REQ-AUTH-5 Reject failed login (Must)

IF the email or the password is wrong, THEN THE system SHALL reject the login with `INVALID_CREDENTIALS` [401] and one generic message that does not reveal which of the two is wrong.

Traces: tech.md (Security)

Acceptance criteria: unknown email and wrong password produce the same message, code and HTTP status.

#### REQ-AUTH-6 Throttle login attempts (Should)

IF 5 consecutive login attempts for the same email fail within 15 minutes, THEN THE system SHALL reject every login attempt for that email for the next 15 minutes, including attempts with the correct password, with `TOO_MANY_ATTEMPTS` [429].

Traces: tech.md (Security); A-2

Acceptance criteria: attempts 1 to 5 fail with the generic message; attempt 6 with the correct password returns 429; after 15 minutes (simulated clock) login works.

#### REQ-AUTH-7 Log out (Must)

WHEN a user logs out, THE system SHALL end the session so that the session cookie no longer authenticates any request.

Traces: tech.md (Security)

Acceptance criteria: a request with the old cookie after logout is treated as unauthenticated.

#### REQ-AUTH-8 Session expiry (Should)

WHILE a session has had no request for 60 minutes, THE system SHALL treat requests with that session as unauthenticated.

Traces: tech.md (Security); A-2

Acceptance criteria: with 60 minutes of idle time simulated, a protected request is redirected to login; with 59 minutes it succeeds.

#### REQ-AUTH-9 Require login (Must)

IF an unauthenticated request targets a protected route, THEN THE system SHALL redirect an HTML request to the login page and answer an API request with `UNAUTHENTICATED` [401].

Traces: BR-2; tech.md (Security)

Acceptance criteria: every protected route is covered by one test that sends no session.

### Group 3: Creating debates and assigning participants

**User Story:** As a Facilitator, I want to create a debate and put participants into the Pro and Con teams, so that a structured debate can start.

#### REQ-DEB-1 Create debate (Must)

WHEN a Facilitator submits a title and a central claim, THE system SHALL create a debate in state `OPEN` with exactly two teams, Pro and Con, and a central claim with base weight 0.5, and make that Facilitator its owner.

Traces: BR-3, BR-5, BR-11; scope 2

Acceptance criteria: the new debate has status `OPEN`, two teams, claim weight 0.5, and appears in the owner's debate list.

#### REQ-DEB-2 Reject invalid debate values (Must)

IF the title is empty or longer than 100 characters, or the central claim is empty or longer than 500 characters, after trimming, THEN THE system SHALL create no debate and return `VALIDATION_ERROR` [422].

Traces: A-10

Acceptance criteria: empty title, 101-character title, empty claim and 501-character claim each create nothing; 100-character title and 500-character claim are accepted.

#### REQ-DEB-13 Only Facilitators create debates (Must)

IF a Participant requests to create a debate, THEN THE system SHALL create no debate and return `FORBIDDEN` [403].

Traces: BR-1, BR-2

Acceptance criteria: a valid creation request from a Participant creates nothing and returns 403.

#### REQ-DEB-3 Assign participant to a team (Must)

WHILE a debate is `OPEN`, WHEN its owner assigns a registered Participant, identified by email, to Pro or Con, THE system SHALL add that Participant to the chosen team.

Traces: BR-2, BR-4; scope 2

Acceptance criteria: after assignment the Participant sees the debate in their list and can add arguments for that team.

#### REQ-DEB-4 Reject unknown participant (Must)

IF the email given for assignment does not belong to a registered Participant, THEN THE system SHALL leave the memberships unchanged and return `USER_NOT_FOUND` [404].

Traces: BR-1, BR-4

Acceptance criteria: an unregistered email and the email of a Facilitator are both rejected and no membership row is added.

#### REQ-DEB-14 Reject double assignment (Must)

IF the Participant already belongs to a team in this debate, THEN THE system SHALL leave the memberships unchanged and return `ALREADY_MEMBER` [409].

Traces: BR-4

Acceptance criteria: assigning a Pro member again to Pro or to Con is rejected and the Participant stays only in Pro.

#### REQ-DEB-15 Owner-only actions (Must)

IF a member who is not the owner requests to assign a participant or to close the debate, THEN THE system SHALL change nothing and return `FORBIDDEN` [403].

Traces: BR-2

Acceptance criteria: an assigned Participant's assign request and close request are each rejected with 403 and nothing changes.

### Group 4: Viewing debates

**User Story:** As a user, I want to see the debates I take part in, and only those, so that I can follow them and my debates stay private.

#### REQ-DEB-5 List debates (Must)

WHEN a logged-in user opens the debate list, THE system SHALL show every debate the user is a member of, each with its title and status, ordered by creation time with the newest first.

Traces: scope 7

Acceptance criteria: a user sees their own debates and no others, in the stated order.

#### REQ-DEB-17 Filter the debate list (Should)

WHEN a user selects the `OPEN` or `CLOSED` filter on the debate list, THE system SHALL show only the user's debates in that state.

Traces: scope 7

Acceptance criteria: with one open and one closed debate, each filter shows exactly one.

#### REQ-DEB-6 Members only (Must)

THE system SHALL let only the members of a debate view it, its graph and its result.

Traces: legal-privacy.md (Visibility)

Acceptance criteria: covered by the authorization matrix of REQ-NFR-9.

#### REQ-DEB-16 Non-members get not found (Must)

IF a logged-in user who is not a member requests any page or API endpoint of a debate, THEN THE system SHALL respond `NOT_FOUND` [404], the same response as for a debate that does not exist.

Traces: legal-privacy.md (Visibility); A-5

Acceptance criteria: for the debate page, graph and result, in HTML and API, a non-member's response is identical in status and body to the response for a non-existing debate id.

### Group 5: Closing debates

**User Story:** As a Facilitator, I want to close a debate and freeze its result, so that the outcome is final and can be reviewed later.

#### REQ-DEB-8 Confirm before closing (Must)

WHEN the owner chooses to close a debate, THE system SHALL first show a confirmation that states that closing is irreversible and that the result becomes visible to participants.

Traces: ui.md (confirmation of irreversible actions); BR-5, BR-18

Acceptance criteria: the confirmation text contains both statements; declining it leaves the debate `OPEN`.

#### REQ-DEB-7 Close debate (Must)

WHILE a debate is `OPEN`, WHEN its owner confirms closing, THE system SHALL, in one transaction, compute the result, store it with the debate, set the state to `CLOSED`, and record the closing time.

Traces: BR-5, BR-19; scope 7

Acceptance criteria: after closing, the state is `CLOSED`, a stored result exists, and the closing time is set.

#### REQ-DEB-9 Closing failure keeps the debate open (Must)

IF computing or storing the result fails while closing, THEN THE system SHALL keep the debate `OPEN`, store no partial result, and show an error message.

Traces: BR-5, BR-19

Acceptance criteria: with the engine forced to raise an error, the debate is still `OPEN` and has no stored result.

#### REQ-DEB-12 Concurrent write during close (Should)

IF a mutating request for a debate arrives while that debate is being closed, THEN THE system SHALL either complete the request before the close or reject it with `DEBATE_CLOSED` [409], so that the stored result always matches the stored graph.

Traces: BR-6, BR-19; REQ-NFR-6

Acceptance criteria: in a test that sends an add-argument request concurrently with closing, 50 times, the stored result always equals a fresh calculation on the stored graph.

#### REQ-DEB-10 Closed debate is read-only (Must)

WHILE a debate is `CLOSED`, IF a mutating request for it arrives, THEN THE system SHALL change nothing and return `DEBATE_CLOSED` [409].

Traces: BR-5, BR-6; scope 7

Acceptance criteria: each mutating endpoint (add, edit, delete argument; set weight; assign participant; close) is tested against a closed debate and returns 409 with no data change.

#### REQ-DEB-11 View a closed debate (Must)

WHEN a member opens a `CLOSED` debate, THE system SHALL show its graph and its stored result without any edit controls.

Traces: BR-19; scope 7

Acceptance criteria: the closed debate opens from the list with graph and result, and the page contains no add, edit, delete, weight or close control.
