# Skill: debate-scenario-to-tests (evidence of use)

Part A was run on 2026-12-27 on a team member's Windows machine (Python 3.10), outside Kiro, by the AI assistant (Claude Code) that helped write the Skill, to check the scripts. Part B must be done in Kiro by the team. Outputs below are copied from the actual runs and not edited. The commands were run with `python` (Python 3.10); `SKILL.md` uses `uv run python`, the project's standard command (`tech.md`). The scripts use only the standard library and behave the same with both.

## Part A: script runs

### A.1 Self-test of the reference implementation

`python .kiro/skills/debate-scenario-to-tests/scripts/compute_expected.py --self-test`

```
PASS  CALC-1 F({}): got 0.0, expected 0.0
PASS  CALC-1 F({0.5}): got 0.5, expected 0.5
PASS  CALC-1 F({0.5, 0.5}): got 0.75, expected 0.75
PASS  CALC-1 F({0.2, 0.5, 0.5}): got 0.8, expected 0.8
PASS  CALC-1 F order: got 0.8, expected 0.8
PASS  CALC-2 0.5; none; none: got 0.5, expected 0.5
PASS  CALC-2 0.5; {0.5}; none: got 0.25, expected 0.25
PASS  CALC-2 0.5; none; {0.5}: got 0.75, expected 0.75
PASS  CALC-2 0.8; {0.6}; {0.6}: got 0.8, expected 0.8
PASS  CALC-2 0.5; {0.5, 0.5}; {0.5}: got 0.375, expected 0.375
PASS  CALC-2 0.4; {0.2}; {0.5, 0.5}: got 0.73, expected 0.73
PASS  CALC-3 chain leaf L: got 0.8, expected 0.8
PASS  CALC-3 chain B: got 0.12, expected 0.12
PASS  CALC-3 chain claim: got 0.56, expected 0.56
PASS  CALC-11 impact of B on claim: got 0.06000000000000005, expected 0.06
PASS  CALC-11 impact of L on B: got -0.48, expected -0.48
PASS  CALC-5 empty debate: got 0.5, expected 0.5
PASS  CALC-4 0.51: got PRO, expected PRO
PASS  CALC-4 0.49: got CON, expected CON
PASS  CALC-4 0.5: got TIE, expected TIE
PASS  CALC-4 0.5000000005: got TIE, expected TIE
PASS  CALC-5 empty winner: got TIE, expected TIE
PASS  CALC-3 chain winner: got PRO, expected PRO
PASS  CALC-3 1000-deep chain: got ok, expected ok

24/24 passed
```

### A.2 Scenario to test file

`tests/scenarios/chain.json` (from `assets/examples/chain.json`, with the hand-computed values of REQ-CALC-3 and REQ-CALC-11):

```
> python .kiro/skills/debate-scenario-to-tests/scripts/validate_scenario.py tests/scenarios/chain.json
VALID: scenario 'chain' with 2 argument(s)

> python .kiro/skills/debate-scenario-to-tests/scripts/compute_expected.py tests/scenarios/chain.json
Scenario 'chain': winner PRO, claim strength 0.560000

  node  side   relation  target   weight   strength     impact
     1  CLAIM  -              -    0.500   0.560000          -
     2  PRO    SUPPORT        1    0.600   0.120000  +0.060000
     3  CON    ATTACK         2    0.800   0.800000  -0.480000

> python .kiro/skills/debate-scenario-to-tests/scripts/render_tests.py tests/scenarios/chain.json
wrote tests/unit/test_scenario_chain.py
```

`tests/scenarios/mixed_sides.json` (6 arguments, both sides on two levels, with the hand-computed values below in `expected`):

```
Scenario 'mixed_sides': winner PRO, claim strength 0.736000

  node  side   relation  target   weight   strength     impact
    10  CLAIM  -              -    0.500   0.736000          -
    11  PRO    SUPPORT       10    0.700   0.820000  +0.246000
    12  PRO    SUPPORT       10    0.400   0.400000  +0.036000
    13  CON    ATTACK        10    0.600   0.420000  -0.210000
    14  CON    ATTACK        11    0.500   0.500000  -0.150000
    15  PRO    ATTACK        13    0.300   0.300000  -0.180000
    16  PRO    SUPPORT       11    0.900   0.900000  +0.470000
```

Hand check of the claim, from BR-12 and BR-13: argument 11 = 0.7 + 0.3 × (0.9 − 0.5) = 0.82; argument 13 = 0.6 − 0.6 × 0.3 = 0.42; supporters of the claim F(0.82, 0.4) = 1 − 0.18 × 0.6 = 0.892; claim = 0.5 + 0.5 × (0.892 − 0.42) = 0.736. Impact of 11: without it the claim is 0.5 − 0.5 × (0.42 − 0.4) = 0.49, so 0.736 − 0.49 = 0.246. Both match the table.

Generated files: `tests/unit/test_scenario_chain.py`, `tests/unit/test_scenario_mixed_sides.py` (4 tests each: REQ-CALC-3, 4, 6, 11).

### A.3 The scripts reject wrong input

Invalid scenario (Pro attacks the claim, weight 1.2, a cycle, a missing target):

```
INVALID: 5 problem(s)
- argument 3: weight must be a finite number in [0, 1] (BR-10)
- argument 2: a PRO argument may only SUPPORT the central claim, not ATTACK (BR-20)
- argument 5: target 9 does not exist (BR-7)
- argument 3: target chain contains a cycle (BR-7)
- argument 4: target chain contains a cycle (BR-7)
```

Wrong hand value (claim strength 0.6 instead of 0.56):

```
HAND VALUES DIFFER FROM THE REFERENCE:
- claim_strength: hand 0.6, reference 0.56
```

Overwrite and writing outside `tests/`:

```
tests\unit\test_scenario_chain.py exists; use --force to regenerate
refusing to write outside C:\Users\batel\Downloads\kiro pro\tests
```

### A.4 The generated tests work and catch a bug

The engine (`app/domain/dfquad.py`) does not exist yet (task T-3). In the project the generated tests therefore stop at import, as expected:

```
E   ModuleNotFoundError: No module named 'app'
```

To check that the generated files are valid tests, they were copied to a temporary folder outside the project and run with pytest against a throw-away engine written for this check only, which follows the interface of `dfquad-result/design.md` §3.1:

```
correct engine:                    8 passed
engine with attack and support swapped:
FAILED test_scenario_chain.py::test_req_calc_3_scenario_chain_strengths
FAILED test_scenario_chain.py::test_req_calc_4_scenario_chain_winner
FAILED test_scenario_chain.py::test_req_calc_11_scenario_chain_impacts
FAILED test_scenario_mixed_sides.py::test_req_calc_3_scenario_mixed_sides_strengths
FAILED test_scenario_mixed_sides.py::test_req_calc_4_scenario_mixed_sides_winner
FAILED test_scenario_mixed_sides.py::test_req_calc_11_scenario_mixed_sides_impacts
6 failed, 2 passed
```

The two order-independence tests still pass with the bug, which is correct: the bug is deterministic.

## Part B: use in Kiro

Done by the team in Kiro IDE on 2026-12-27. The screenshots are in `evidence.docx`, one per step, each with a caption.

1. **The Skill is in the project.** `.kiro/skills/debate-scenario-to-tests/` contains `SKILL.md`, `assets/`, `references/` and `scripts/`. Screenshot 1.
2. **Run with the slash command.** In a new chat: `/debate-scenario-to-tests a Con argument with weight 0.7 attacks the claim, and a Pro argument with weight 0.4 attacks that Con argument`. Screenshot 2 shows the request and the start of the answer; screenshot 3 shows the table, the hand check and the checklist.
3. **What Kiro did.**
   - Loaded the steering files and followed the Skill steps: self-test (24 of 24 passed), wrote `tests/scenarios/con_attacked_by_pro.json` with invented text, validated it (VALID), showed the table, generated `tests/unit/test_scenario_con_attacked_by_pro.py` with `render_tests.py`, and reported the review checklist.
   - Result: claim strength 0.29, winner Con. Kiro showed the hand check (argument 2: 0.7 - 0.7 x 0.4 = 0.42; claim: 0.5 - 0.5 x 0.42 = 0.29) and put these values in `expected`; the reference implementation agreed.
   - Found that `uv` is not installed and ran the scripts with the system Python 3.10, and said so in its report.
   - Ran pytest: it stops at import with `ModuleNotFoundError: No module named 'app'`, as expected before task T-3.
4. **Run without the slash command.** Not done yet. To do: ask in a new chat "write DF-QuAD tests for this debate: ..." without `/debate-scenario-to-tests`, and record whether the Skill was activated by its description.

| Date | Who | Request | Result | Problems found |
|---|---|---|---|---|
| 2026-12-27 | Team | `/debate-scenario-to-tests` Con 0.7 attacks the claim, Pro 0.4 attacks the Con argument | All steps done; winner Con, claim strength 0.29; scenario and test file created | Checklist items 6 and 7: Kiro said it did not open the generated file to confirm the test names and the imports, so it reported these two items without checking them. `uv` is not installed on the machine. |
