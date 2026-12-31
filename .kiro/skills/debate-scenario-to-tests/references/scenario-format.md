# Scenario format

A scenario is one JSON file in `tests/scenarios/<name>.json`. JSON is used instead of YAML or TOML so the scripts need only the Python standard library on every Python version the team uses.

| Field | Required | Meaning |
|---|---|---|
| `name` | yes | snake_case, starts with a letter, at most 50 characters. Used in the test file name and test names. |
| `description` | no | One sentence: what the scenario checks. |
| `requirements` | no | Requirement IDs the scenario is about, e.g. `["REQ-CALC-3"]`. Written into the test file docstring. |
| `claim` | yes | `{ "id": <int>, "text": "<1 to 500 characters>" }`. The base weight of the claim is always 0.5 (BR-11) and is not given. |
| `arguments` | yes | List of arguments, at most 200 (A-14). May be empty. |
| `expected` | no | Hand-computed values. The reference implementation must agree with them within 1e-9, or the scripts stop. |

## Argument

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | Integer, unique, different from the claim id |
| `side` | yes | `PRO` or `CON` (the author's team, BR-20) |
| `target` | yes | Id of the claim or of another argument (BR-7) |
| `relation` | yes | `SUPPORT` or `ATTACK`, allowed by BR-20 for this side and target |
| `weight` | yes | Base weight, a number in [0, 1] (BR-10) |
| `text` | no | 1 to 500 characters (BR-9); invented text only |

BR-20 in short: Pro supports the claim and Pro arguments and attacks Con arguments; Con attacks the claim and Pro arguments and supports Con arguments.

## Expected (optional)

```json
"expected": {
  "claim_strength": 0.56,
  "winner": "PRO",
  "strengths": { "2": 0.12 },
  "impacts": { "2": 0.06 }
}
```

Keys of `strengths` and `impacts` are node ids as strings (JSON object keys). Any subset of nodes may be listed.

## Examples
- `assets/examples/chain.json`: the chain example of REQ-CALC-3 and REQ-CALC-11, with hand-computed values.
- `assets/examples/mixed_sides.json`: both sides on two levels, with hand-computed values for the claim and for arguments 11 and 13.
