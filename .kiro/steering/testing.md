---
inclusion: fileMatch
fileMatchPattern: "**/test_*.py"
---

# Testing Standards

- Every requirement has at least one test that references its ID in the test name.
- Required negative cases: unauthorized role, wrong owner, closed debate, invalid weight, empty or oversize text, cycle attempt, unknown target.
- DF-QuAD tests: hand-computed examples from the paper, empty sets, single attacker, single supporter, order independence, bounds in [0, 1], tie.
- AI-generated tests must be reviewed: assertions use independently computed expected values, not values copied from the implementation output.
