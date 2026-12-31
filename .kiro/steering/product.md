---
inclusion: always
---

# DebateBoard: Product Context

DebateBoard helps a facilitator run a classroom debate as an argument graph and decide the outcome with a transparent, deterministic calculation (DF-QuAD).

Team: Batel Bakala, Sapir Aharoni, Moriya Cohen. Course: Spec-Driven Development in the AI Era (BGU, Oct 2026 semester).

## Problem
Debates run orally or on a board. It is unclear which arguments were made, which answered which, and which were refuted. The facilitator decides by general impression, students get no explained feedback, and nothing is recorded afterwards.

## Users (actors)
- **Facilitator** (teacher, lecturer, debate-club leader): creates a debate, defines the central claim and the two teams, assigns participants, sets base weights, closes the debate, publishes the result.
- **Participant** (student): adds arguments for their own team, links each argument as support or attack of an existing node, views the graph and the result.

## In scope
1. Registration and login with role Facilitator or Participant.
2. Create a debate: central claim, two teams (Pro / Con), assign participants to teams.
3. Add an argument and link it as support or attack to the central claim or to another argument.
4. Facilitator sets a base weight in [0, 1] per argument.
5. Compute strength of every argument and of the central claim with DF-QuAD; declare the stronger side.
6. Show the argument graph and a result screen that explains which arguments influenced the outcome.
7. Close a debate (then read-only) and browse closed debates.

## Out of scope (do not build, do not design for)
- Real-time collaboration, live cursors, notifications, chat.
- Automatic analysis of argument text (NLP or LLM scoring).
- More than one central claim per debate, more than two teams.
- Admin role, user management UI, password reset by email, social login.
- Export to PDF/CSV, mobile app, public sharing links.

## Success criteria (measurable)
- Same debate input always produces the same numeric result (compared at 1e-9 tolerance).
- Result calculation for a debate with 200 arguments completes in under 1 second on a standard laptop (4 cores, 8 GB RAM).
- Graph view renders a 100-argument debate in under 2 seconds.
- Principal journey (register, create debate, add arguments, set weights, close, view result) works end to end in the live demo.

## Assumptions
- UI language is English with left-to-right layout (changed from Hebrew on 2027-01-02, requirements v1.2); code, comments, commits and specs are in English.
- Each argument has exactly one target (parent), so the graph is a tree and cannot contain cycles.
- Deployment is a single small web application, not a multi-tenant cloud service.

## Glossary
- **Central claim**: the statement under debate; root of the graph.
- **Argument**: a node with text, owner, team and base weight.
- **Relation**: edge from an argument to its target, type `SUPPORT` or `ATTACK`.
- **Base weight (v0)**: facilitator-assigned value in [0, 1].
- **Strength (sigma)**: DF-QuAD computed value in [0, 1].
