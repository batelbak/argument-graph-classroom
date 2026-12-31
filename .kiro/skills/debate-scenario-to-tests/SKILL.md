---
name: debate-scenario-to-tests
description: Turn a DebateBoard debate scenario (central claim, Pro and Con arguments, support and attack relations, base weights) into pytest tests for the DF-QuAD engine, with expected strengths, winner and impacts computed by an independent reference implementation. Use when writing or extending DF-QuAD tests, when asked to test a debate example, check hand-computed strengths, or add a regression test for a calculation bug.
license: MIT
metadata:
  version: "1.0"
  project: DebateBoard
---

# Debate scenario to tests

Creates a pytest file that checks `app.domain.dfquad.compute` against a debate scenario. The expected numbers come from `scripts/compute_expected.py`, a separate reference implementation of BR-12 to BR-16 (`.kiro/steering/domain-rules.md`). They never come from running the application code (`.kiro/steering/testing.md`).

All commands run from the repository root. The scripts are in `.kiro/skills/debate-scenario-to-tests/scripts/`. Run them with `uv run python` (`tech.md`); they use only the Python standard library.

## Steps

1. **Check the reference implementation.** Run `uv run python .kiro/skills/debate-scenario-to-tests/scripts/compute_expected.py --self-test`. It recomputes the hand-calculated examples of `dfquad-result/requirements.md`. If any case fails, stop and report it to the user; do not generate tests.

2. **Write the scenario file.** Save it as `tests/scenarios/<name>.json`, starting from `.kiro/skills/debate-scenario-to-tests/assets/scenario-template.json`. The format is in `.kiro/skills/debate-scenario-to-tests/references/scenario-format.md`. Rules:
   - `name` is snake_case and becomes part of the test names.
   - Use only invented text and names (REQ-NFR-14).
   - If the user gave hand-computed values, put them in `expected`. The reference implementation then checks them too.
   - If the user's description is ambiguous (missing weight, unclear target), ask instead of guessing.

3. **Validate.** Run `uv run python .kiro/skills/debate-scenario-to-tests/scripts/validate_scenario.py tests/scenarios/<name>.json`. It checks the tree (BR-7), the side and relation rule (BR-20), weights in [0, 1] (BR-10), text length (BR-9) and the 200-argument limit (A-14). Fix the scenario until it passes. Never weaken the validator to make a scenario pass.

4. **Compute the expected values.** Run `uv run python .kiro/skills/debate-scenario-to-tests/scripts/compute_expected.py tests/scenarios/<name>.json`. Show the user the table it prints (strength, impact, winner). For a scenario with up to 4 arguments, also show one line of the calculation for the claim, so the user can check it by hand.

5. **Generate the tests.** Run `uv run python .kiro/skills/debate-scenario-to-tests/scripts/render_tests.py tests/scenarios/<name>.json`. It writes `tests/unit/test_scenario_<name>.py` and refuses to overwrite an existing file unless `--force` is given. Use `--force` only if the user asked to regenerate. Every generated file has four tests with fixed requirement IDs: REQ-CALC-3 (strengths), REQ-CALC-4 (winner), REQ-CALC-6 (order independence) and REQ-CALC-11 (impacts). They do not test REQ-CALC-1 (aggregation) and REQ-CALC-2 (combination) on their own; those need direct unit tests of `aggregate` and `combine` in task T-3.

6. **Review.** Go through `.kiro/skills/debate-scenario-to-tests/references/review-checklist.md` and tell the user the result of each item. If `app/domain/dfquad.py` does not exist yet, say that the tests will fail until task T-3 is done; that is expected.

## Rules

- Do not import or run application code (`app/`) to get expected values.
- Do not edit numbers in a generated test file. Change the scenario and generate again.
- Write files only under `tests/scenarios/` and `tests/unit/`.
- The scripts use only the Python standard library and make no network calls. Do not add dependencies to them.
- If `domain-rules.md` changes BR-12 to BR-16, update `scripts/compute_expected.py` and its self-test cases first, in a separate commit, before generating new tests.
