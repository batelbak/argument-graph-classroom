# Design: DF-QuAD Result

Version 1.0 | Date: 2026-12-17 | Requirements: `dfquad-result/requirements.md` v1.0
Shared architecture, data model, error precedence and transactions: `.kiro/specs/system-design.md`. Formulas: `domain-rules.md` BR-12 to BR-17, not repeated here.

## 1. Overview

This feature covers the DF-QuAD calculation, the decision of the winner, the stored snapshot on close, the owner preview and the result screen with its explanation. It covers REQ-CALC-1 to REQ-CALC-14.

## 2. Components

| Module | Responsibility | Requirements |
|---|---|---|
| `app/domain/dfquad.py` | Pure engine: aggregate, combine, compute, winner, impact | CALC-1 to 6, CALC-11 |
| `app/services/result_service.py` | Preview, snapshot for close, stored result, visibility, view models | CALC-7 to 10, 12 to 14 |
| `app/repositories/results.py` | Read and write `results` and `result_nodes` | CALC-9, CALC-14 |
| `app/web/api/results.py`, `app/web/pages/results.py` | `GET /api/debates/{id}/result`, `GET /debates/{id}/result` | CALC-8, CALC-10 |
| `app/templates/results/result.html` | Result screen, explanation tree, feedback, statement | CALC-10, 12, 13 |

## 3. Engine (`app/domain/dfquad.py`)

### 3.1 Interface

```python
ENGINE_VERSION = "dfquad-1"
TOLERANCE = 1e-9

@dataclass(frozen=True)
class EngineNode:
    id: int
    base_weight: float
    target_id: int | None          # None only for the central claim
    relation: Relation | None      # None only for the central claim

@dataclass(frozen=True)
class NodeOutcome:
    id: int
    base_weight: float
    strength: float
    impact: float | None           # None for the central claim

@dataclass(frozen=True)
class EngineResult:
    claim_id: int
    claim_strength: float
    winner: Winner                 # StrEnum in app/domain/model.py: PRO, CON or TIE
    nodes: tuple[NodeOutcome, ...] # sorted by id

def aggregate(values: Sequence[float]) -> float: ...            # BR-12
def combine(v0: float, va: float, vs: float) -> float: ...      # BR-13
def decide_winner(claim_strength: float) -> Winner: ...         # BR-15
def compute(nodes: Sequence[EngineNode]) -> EngineResult: ...   # BR-14, impact
```

The module imports only the standard library and `app/domain`. It does not read the clock, randomness, the user or any file (BR-17, REQ-CALC-6).

### 3.2 Algorithm

1. Check the input with `validate_tree` (`argument-graph/design.md` 3.2). An invalid tree raises `EngineInputError`. During close this rolls the transaction back (REQ-DEB-9).
2. Group the children of every node by target. Sort each group by node id.
3. Build a post-order list from the claim with an explicit stack, not recursion, so a 1000-deep chain works (REQ-CALC-3).
4. For each node in post-order: take the strengths of its attackers and of its supporters, in id order; `strength = combine(v0, aggregate(attackers), aggregate(supporters))`. A leaf gets `combine(v0, 0, 0) = v0`.
5. Clamp every strength to [0, 1]. The exact formula stays in [0, 1]; the clamp removes floating-point rounding just outside the range.
6. Impact of each argument c on its target p (REQ-CALC-11): recompute p's strength from the same stored child strengths without c, and `impact(c) = strength(p) - that value`. Nothing else is recalculated.
7. `decide_winner(strength(claim))`: `PRO` above 0.5 + 1e-9, `CON` below 0.5 - 1e-9, otherwise `TIE`.

Children are always handled in ascending id order. Floating-point addition is not associative, so a fixed order makes the result identical however the rows were read (REQ-CALC-6, REQ-NFR-4, system design D-8).

Cost: steps 2 to 5 are linear in the number of nodes. Step 6 costs the sum of k squared over all nodes with k children, at most 200 squared = 40,000 simple operations for a debate of 200 arguments that all target the claim. This is far below the 1 second limit of REQ-NFR-1.

### 3.3 Worked example (REQ-CALC-3 and REQ-CALC-11)
Claim (0.5) is supported by B (0.6). B is attacked by L (0.8).
- L is a leaf: 0.8.
- B: attackers {0.8}, supporters {}: va = 0.8 >= vs = 0, so 0.6 - 0.6 x 0.8 = 0.12.
- Claim: supporters {0.12}: 0.5 + 0.5 x 0.12 = 0.56. Winner `PRO`.
- Impact of B on the claim: 0.56 - 0.5 = +0.06. Impact of L on B: 0.12 - 0.6 = -0.48.

## 4. Result service

```python
class ResultService:
    def get_result(self, user: User, debate_id: int) -> ResultView: ...
    def build_snapshot(self, nodes: Sequence[NodeRow]) -> Snapshot: ...   # used by DebateService.close
```

`get_result`:
1. `load_for_member`, else `NOT_FOUND` [404].
2. Debate `CLOSED`: read `results` and `result_nodes` and build the view from them. The engine is not called (REQ-CALC-14, BR-19). `preview = false`.
3. Debate `OPEN` and caller is the owner: load the current nodes, call `compute`, build the view, store nothing (REQ-CALC-7). `preview = true`. This is a read, so no write transaction is opened.
4. Debate `OPEN` and caller is a Participant: `RESULT_NOT_PUBLISHED` [403] (REQ-CALC-8).

`build_snapshot` calls `compute` and returns the rows for `results` (winner, claim strength, `ENGINE_VERSION`, `computed_at`) and `result_nodes` (base weight, strength, impact for every node). `computed_at` is set by the service with the injected clock, never by the engine (REQ-CALC-9).

## 5. Result format

`GET /api/debates/{id}/result`:

```json
{
  "debate_id": 7,
  "preview": false,
  "winner": "PRO",
  "claim_strength": 0.56,
  "method": "DF-QuAD",
  "citation": "Rago, Toni, Aurisicchio, Baroni. Discontinuity-Free Decision Support with Quantitative Argumentation Debates. KR 2016.",
  "nodes": [
    { "id": 70, "kind": "CLAIM", "text": "...", "base_weight": 0.5, "strength": 0.56, "impact": null, "children": [71] },
    { "id": 71, "kind": "ARGUMENT", "side": "PRO", "author": { "id": 3, "display_name": "Noa" }, "relation": "SUPPORT", "target_id": 70,
      "text": "...", "base_weight": 0.6, "strength": 0.12, "impact": 0.06, "children": [72] }
  ],
  "my_feedback": [
    { "argument_id": 71, "status": "WEAKENED", "attackers": [ { "id": 72, "text": "...", "strength": 0.8 } ] }
  ]
}
```

- Numbers are returned unrounded. Rounding to 3 decimals happens only in the HTML view (REQ-CALC-10).
- `my_feedback` is present only for an assigned Participant on a closed debate (REQ-CALC-12). Status is `STRENGTHENED` if strength > base weight + 1e-9, `WEAKENED` if strength < base weight - 1e-9, otherwise `UNCHANGED`.
- The citation text is checked against the paper in the first step of task T-3 (system design section 8, item 8).

## 6. Result screen (`result.html`)

- Header: the winner in words, the claim strength with 3 decimals, and a "preview, not published" banner when `preview` is true.
- Explanation: the direct children of the claim, ordered by the size of their impact, largest first. Each row shows side, text, base weight, strength and the signed impact, for example "+0.060". A value that rounds to zero is shown as "0.000", never "-0.000". Each argument with children is a native `<details>` element. Opening it shows its children with the same fields (REQ-CALC-10). `<details>` works with the keyboard and screen readers without extra script (REQ-NFR-17).
- Participant section "My arguments": each own argument with strengthened, weakened or unchanged, and the text and strength of each attacker (REQ-CALC-12). The status uses a word and an icon, not color alone.
- Transparency box on every result screen, including the preview (REQ-CALC-13): in Hebrew, that the result is a computation over weights set by the facilitator and not an objective judgment; the weights used (they are in every row); the method name DF-QuAD and the citation.

## 7. Sequence: participant opens the result

```mermaid
sequenceDiagram
  actor P as Participant
  participant W as web/results
  participant S as ResultService
  participant E as domain.dfquad
  participant D as SQLite
  P->>W: GET /debates/7/result
  W->>S: get_result(user, 7)
  S->>D: load debate and membership
  alt not a member
    S-->>W: NOT_FOUND 404
  else debate OPEN and caller is a Participant
    S-->>W: RESULT_NOT_PUBLISHED 403
  else debate OPEN and caller is the owner
    S->>D: load nodes
    S->>E: compute(nodes)
    E-->>S: EngineResult
    S-->>W: view with preview true
  else debate CLOSED
    S->>D: load results and result_nodes
    S-->>W: view from stored values
  end
  W-->>P: result page or error page
```

## 8. Error mapping

| Condition | Code [status] | Requirement |
|---|---|---|
| Debate missing or caller not a member | `NOT_FOUND` [404] | REQ-DEB-16 |
| Participant asks for the result of an open debate | `RESULT_NOT_PUBLISHED` [403] | CALC-8 |
| Engine receives an invalid tree | `EngineInputError`, mapped to `INTERNAL_ERROR` [500] (`tech.md`) | REQ-DEB-9 |

## 9. Test strategy

Expected values in unit tests come from the hand-computed examples in the requirements, not from running the code (`testing.md`).

| Requirements | Level | Approach |
|---|---|---|
| CALC-1, 2 | Unit | Every example listed in the requirements, compared with tolerance 1e-9 |
| CALC-1 | Property-based (hypothesis) | `aggregate` result in [0, 1]; same value within tolerance for every permutation |
| CALC-2, 3 | Property-based | Strength always in [0, 1]; adding an attacker never raises a node's strength and adding a supporter never lowers it (a property that follows from BR-13 and catches sign errors) |
| CALC-3 | Unit | The chain example; a 1000-deep chain finishes without `RecursionError` |
| CALC-4, 5 | Unit | 0.51, 0.49, 0.5, 0.5000000005; only the claim gives 0.5 and `TIE` |
| CALC-6 | Unit | Same debate with input order shuffled 100 times gives identical results; import-rule test for `app/domain` |
| CALC-11 | Unit | Impacts +0.06 and -0.48 in the chain example |
| CALC-7, 8 | Integration | Preview stores nothing; Participant gets 403 before close and 200 after |
| CALC-9, 14 | Integration | Stored values equal a fresh calculation; after replacing `compute` with a stub that returns other numbers, the closed debate still shows the stored numbers |
| CALC-10, 12, 13 | End-to-end (Playwright) | Direct children listed, expand shows children, feedback for the chain example, statement and citation present in result and preview |

## 10. Risk specific to this feature

| Risk | Mitigation |
|---|---|
| BR-12 or BR-13 differs from the paper | Compare with the paper as the first step of task T-3 (system design section 8, item 8). If it differs, update `domain-rules.md` and the examples in the requirements first, then the engine |