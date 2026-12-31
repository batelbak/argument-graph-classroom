# Skill: debate-scenario-to-tests (rationale)

Milestone: Skill, due 2026-12-28. Location: `.kiro/skills/debate-scenario-to-tests/`.

## 1. The recurring task it solves

DebateBoard's core is the DF-QuAD engine (BR-12 to BR-17). Every task that touches it needs tests with correct expected numbers: the engine itself (T-3), the stored result on close (T-10), the result screen (T-12), regression tests for calculation bugs, and the performance scenarios (REQ-NFR-1). The team writes such tests again and again.

Two problems make this task error-prone:
- Computing strengths and impacts by hand is slow and easy to get wrong beyond 3 or 4 arguments.
- `testing.md` forbids expected values copied from the implementation's output, and risk R-4 in `system-design.md` names exactly this: AI-generated tests that copy the code's output hide formula errors.

The Skill makes the task repeatable: a scenario in, a reviewed pytest file out, with expected values from an independent calculation.

## 2. What it contains

| Part | Purpose |
|---|---|
| `SKILL.md` | The 6-step workflow and the rules Kiro follows |
| `scripts/validate_scenario.py` | Checks a scenario against BR-7, BR-9, BR-10, BR-20 and A-14 before anything is generated |
| `scripts/compute_expected.py` | Independent reference implementation of DF-QuAD; `--self-test` recomputes the hand-calculated examples of `dfquad-result/requirements.md` |
| `scripts/render_tests.py` | Fills the test template; writes only under `tests/`, never overwrites without `--force` |
| `references/scenario-format.md` | Scenario file format |
| `references/review-checklist.md` | What Kiro must check and report after generating |
| `assets/scenario-template.json`, `assets/test_unit.py.tmpl` | Templates |
| `assets/examples/` | The chain example (REQ-CALC-3, REQ-CALC-11) and a two-level example with both sides |

## 3. Design choices

| Choice | Alternatives | Reason |
|---|---|---|
| Deterministic scripts do the calculation; the agent only writes the scenario and reviews | Let the agent compute the numbers in chat | An LLM can make arithmetic mistakes; a script gives the same result every time and can be tested (`--self-test`) |
| Reference implementation separate from `app/domain/dfquad.py`, written differently (closed form 1 − ∏(1 − v) for BR-12, no shared code) | Call the app engine to get expected values | Calling the app would copy its bugs into the tests (`testing.md`, R-4) |
| JSON scenario files | YAML, TOML | Standard library only on every Python the team uses: `tomllib` is missing before Python 3.11, and YAML needs a third-party package |
| Optional hand-computed `expected` section, checked against the reference | Trust the reference alone | Two independent sources for small scenarios; a mismatch stops generation |
| Tests call `compute` with `EngineNode` as in `dfquad-result/design.md` §3.1 | Test through the HTTP API | Unit tests are fast and pinpoint the engine; API-level checks are covered by REQ-CALC-9 tests in T-10 |

## 4. Why a custom Skill, and why a Skill

- **Existing Skills:** general test-writing Skills do not know DF-QuAD, the BR-20 side rule or the project's test naming rule (REQ-NFR-19), and none provides an independent reference for the expected values. A custom Skill is needed.
- **Not steering:** steering (`testing.md`) states the rule ("independently computed expected values"). It cannot carry scripts or run a workflow. The Skill implements the rule.
- **Not a hook:** the task starts from a person's scenario, not from a file event. A hook could later run `compute_expected.py --self-test` when `domain-rules.md` changes.
- **Not the MCP server:** the MCP server works on a running application. The Skill works before the engine exists (tests first) and needs no server.

## 5. Safety and permissions

- The scripts use only the Python standard library, make no network calls and do not import `app/`.
- `render_tests.py` writes only under `tests/` of the repository and refuses to overwrite a file without `--force`.
- Scenarios contain only invented text (REQ-NFR-14); the Skill tells the agent to use invented content.
- The agent must not edit numbers in a generated test and must report failing tests as they are (`references/review-checklist.md`).
- The Skill runs no command beyond the three scripts and `pytest`. Kiro asks the developer to approve each command unless the team has trusted it.

## 6. Maintenance

- If BR-12 to BR-16 change in `domain-rules.md`, update `compute_expected.py` and its self-test cases first, in their own commit, then regenerate the scenario tests with `--force`.
- If the engine interface in `dfquad-result/design.md` §3.1 changes, update only `assets/test_unit.py.tmpl`.
- Scenario files in `tests/scenarios/` are the source; generated test files can always be regenerated from them.
- `metadata.version` in `SKILL.md` is raised on every change to the scripts or the template.
- Known limit: the formula has not yet been checked against the paper (Rago et al., KR 2016); see `system-design.md` §8. Both the engine and this reference follow `domain-rules.md`, so a mistake there would affect both. The self-test protects against implementation mistakes, not against a wrong rule.
