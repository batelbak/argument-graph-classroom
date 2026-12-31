# Design: Argument Graph

Version 1.0 | Date: 2026-12-17 | Requirements: `argument-graph/requirements.md` v1.0
Shared architecture, data model, error precedence, security mechanisms and transactions: `.kiro/specs/system-design.md`. This document adds only what is specific to the argument graph.

## 1. Overview

This feature covers adding, editing and deleting arguments, keeping the graph a valid tree, setting base weights, and showing the graph. It covers REQ-ARG-1 to REQ-ARG-23.

## 2. Components

| Module | Responsibility | Requirements |
|---|---|---|
| `app/domain/model.py` | Enums `Side`, `Relation`, `NodeKind`, `Winner` (all `StrEnum`, so they compare equal to their string values); frozen dataclass `TreeNode` | |
| `app/domain/rules.py` | `allowed_relation(...)` (BR-20 table) | ARG-4 |
| `app/domain/tree.py` | `validate_tree(nodes) -> TreeCheck` | ARG-6, ARG-18 |
| `app/services/argument_service.py` | Add, edit, delete | ARG-1 to 10, 18, 22, 23 |
| `app/services/weight_service.py` | Set base weight | ARG-11 to 13, 19, 20 |
| `app/services/graph_query.py` | Debate view with weights filtered by role and status | ARG-14, 15, 17, 21 |
| `app/web/api/arguments.py`, `app/web/pages/debate.py` | API endpoints, debate page, HTMX partials | |
| `app/templates/debates/debate.html`, `partials/argument_list.html` | Page, accessible list view, forms | ARG-15 to 17 |
| `app/static/graph_view.js` | Cytoscape.js drawing | ARG-15, 16, NFR-2 |

## 3. Domain interfaces

```python
class Side(StrEnum): PRO = "PRO"; CON = "CON"
class Relation(StrEnum): SUPPORT = "SUPPORT"; ATTACK = "ATTACK"
class NodeKind(StrEnum): CLAIM = "CLAIM"; ARGUMENT = "ARGUMENT"
class Winner(StrEnum): PRO = "PRO"; CON = "CON"; TIE = "TIE"   # used by the engine result (dfquad-result/design.md)

@dataclass(frozen=True)
class TreeNode:
    id: int
    kind: NodeKind
    target_id: int | None

def allowed_relation(author_side: Side, target_kind: NodeKind,
                     target_side: Side | None, relation: Relation) -> bool: ...

def validate_tree(nodes: Sequence[TreeNode]) -> TreeCheck: ...   # ok, or a reason
```

### 3.1 Allowed relations (BR-20, REQ-ARG-4)
- Target is the central claim: Pro may only `SUPPORT`, Con may only `ATTACK`.
- Target is an argument of the author's own side: only `SUPPORT`.
- Target is an argument of the other side: only `ATTACK`.

This gives exactly the six allowed rows of the table in REQ-ARG-4. For every author and target there is exactly one allowed relation. The UI therefore does not ask the user to choose: it shows the implied relation ("supports" or "attacks") and sends it. The API still receives the relation and checks it, because other clients (tests, MCP) can send any value.

### 3.2 Tree validation (BR-7, REQ-ARG-6, REQ-ARG-18)
`validate_tree` returns a failure reason when:
- there is not exactly one `CLAIM`, or the claim has a target (`ROOT_INVALID`);
- an argument targets itself (`SELF_REFERENCE`);
- an argument targets an id that is not in the set (`ORPHAN`);
- following targets from an argument returns to a node already on the path (`CYCLE`).

It walks each node up to the claim with a visited set and remembers nodes already known to reach the claim, so the cost is linear in the number of nodes (at most 201).

The API cannot create a cycle, because a new argument can only target an existing node and the target never changes (A-7). The service still calls `validate_tree` on the graph after every write, inside the transaction and before commit. This is a second line of defense that REQ-ARG-18 makes testable.

## 4. Service interfaces and check order

```python
class ArgumentService:
    def add(self, user: User, debate_id: int, text: str, target_id: int, relation: Relation) -> ArgumentView: ...
    def edit(self, user: User, debate_id: int, argument_id: int, text: str) -> ArgumentView: ...
    def delete(self, user: User, debate_id: int, argument_id: int) -> None: ...

class WeightService:
    def set_weight(self, user: User, debate_id: int, node_id: int, weight: float) -> NodeWeightView: ...

class GraphQuery:
    def debate_view(self, user: User, debate_id: int) -> DebateGraphView: ...
```

All write methods run in one `BEGIN IMMEDIATE` transaction (system design section 5). Pydantic has already rejected invalid text or weight with `VALIDATION_ERROR` [422] before the service runs.

| Method | Checks in order (first failure wins) |
|---|---|
| `add` | member, else `NOT_FOUND` -> role is `OWNER`, so `FORBIDDEN` (A-6, REQ-ARG-5) -> `OPEN`, else `DEBATE_CLOSED` -> target exists in this debate, else `TARGET_NOT_FOUND` -> `allowed_relation`, else `RELATION_NOT_ALLOWED` -> `validate_tree` on the loaded nodes plus the new node, in memory, else `GRAPH_INVALID` -> fewer than 200 arguments before the insert, else `LIMIT_REACHED` -> insert. All checks run before the insert, in the order of `tech.md`, so nothing is written for a rejected request. |
| `edit` | member -> argument exists in this debate, else `NOT_FOUND` -> caller is the author, else `FORBIDDEN` -> `OPEN` -> update text and `updated_at` only (A-7) |
| `delete` | member -> argument exists -> caller is the author -> `OPEN` -> no argument targets it, else `HAS_CHILDREN` -> delete -> `validate_tree` |
| `set_weight` | member -> node exists in this debate -> caller is the owner, else `FORBIDDEN` (REQ-ARG-19) -> `OPEN` -> node is not the claim, else `CLAIM_WEIGHT_FIXED` (REQ-ARG-20) -> update |

The order of the rule-specific codes follows the list in `tech.md`. With this order the three examples in REQ-NFR-30 return 422, 404 and 403 as required.

The new argument's side is taken from the author's membership, never from the request (REQ-ARG-1, BR-20).

## 5. Interfaces

### 5.1 JSON API

| Endpoint | Request body | Success |
|---|---|---|
| `GET /api/debates/{id}` | none | 200 debate graph (5.2) |
| `POST /api/debates/{id}/arguments` | `{ "text", "target_id", "relation" }` | 201 argument |
| `PATCH /api/debates/{id}/arguments/{argument_id}` | `{ "text" }` | 200 argument |
| `DELETE /api/debates/{id}/arguments/{argument_id}` | none | 204 |
| `PUT /api/debates/{id}/nodes/{node_id}/weight` | `{ "weight" }` | 200 `{ "node_id", "base_weight" }` |

Input rules: `text` is trimmed, 1 to 500 characters (BR-9). `relation` is `SUPPORT` or `ATTACK`. `weight` must be a JSON number (integer or decimal) with 0 <= w <= 1; strings, booleans, `NaN` and infinity are rejected (REQ-ARG-12). Pydantic's default lax mode would turn the string `"0.37"` or `true` into a number, so the field uses strict mode. HTML forms always send strings, so the HTML route converts the form value with an explicit parser that rejects `nan` and `inf` and then calls the same service.

### 5.2 Debate graph format

```json
{
  "id": 7,
  "title": "School uniforms",
  "status": "OPEN",
  "my_role": "PRO",
  "weights_visible": false,
  "claim": { "id": 70, "text": "School uniforms should be required" },
  "arguments": [
    {
      "id": 71,
      "text": "Uniforms reduce social pressure",
      "author": { "id": 3, "display_name": "Noa" },
      "side": "PRO",
      "target_id": 70,
      "relation": "SUPPORT",
      "created_at": "2026-12-20T10:15:00Z"
    }
  ]
}
```

`base_weight` is added to each argument only when `weights_visible` is true: for the owner always, and for every member after close (REQ-ARG-14, REQ-ARG-21). When it is false the key is left out, not set to null, so that the response "contains no weight values". The example data is invented (REQ-NFR-14).

### 5.3 HTML and HTMX
- The debate page has two views of the same data: the Cytoscape graph and an accessible nested list (system design D-11).
- Each list item shows the side label, relation label, text, author, the weight when visible, and the actions the caller may use while the debate is `OPEN`: "reply" (assigned Participants), "edit" and "delete" (author), weight field (owner).
- Forms post to HTML routes that return the updated list partial and the response header `HX-Trigger: graph-changed`. `graph_view.js` listens for that event, fetches `GET /api/debates/{id}` and redraws.
- With no arguments the page shows the claim and the message that no arguments have been added (REQ-ARG-17).

### 5.4 Graph drawing (`graph_view.js`)
- Data is read from `<script type="application/json" id="graph-data">`, written by the template with the `tojson` filter. Labels are passed to Cytoscape as data, so text is never interpreted as HTML (REQ-NFR-10).
- Layout: Cytoscape `breadthfirst`, directed, root is the claim. Edges point from an argument to its target.
- Marks that do not depend on color (REQ-ARG-16):

| Item | Shape or line | Text label | Color |
|---|---|---|---|
| Support edge | Solid line, triangle arrow | "תומך" | Green |
| Attack edge | Dashed line, flat bar arrow end | "תוקף" | Red |
| Pro argument | Rounded rectangle | Prefix "בעד:" | Blue |
| Con argument | Hexagon | Prefix "נגד:" | Orange |
| Central claim | Thick border ellipse | "טענה מרכזית" | Gray |

- Node labels are cut to 60 characters with an ellipsis. Selecting a node shows the full text in a side panel. The full text is always in the list view.
- After the `layoutstop` event the script sets `window.graphReady = true`, which the performance test of REQ-NFR-2 waits for.

## 6. Sequence: add an argument

```mermaid
sequenceDiagram
  actor P as Pro participant
  participant B as Browser
  participant W as web/debate
  participant S as ArgumentService
  participant T as domain.tree and rules
  participant D as SQLite
  P->>B: Reply to argument 74 with text
  B->>W: POST /debates/7/arguments with CSRF header
  W->>W: validate text 1 to 500 after trim
  W->>S: add(user, 7, text, 74, ATTACK)
  S->>D: BEGIN IMMEDIATE
  S->>D: load membership, debate status, all nodes of debate 7
  S->>S: target 74 is among the loaded nodes
  S->>T: allowed_relation(PRO, ARGUMENT, CON, ATTACK)
  T-->>S: true
  S->>T: validate_tree(loaded nodes plus the new node)
  T-->>S: ok
  S->>S: argument count is below 200
  S->>D: INSERT node with side PRO and weight 0.5
  S->>D: COMMIT
  S-->>W: new argument
  W-->>B: list partial and HX-Trigger graph-changed
  B->>W: GET /api/debates/7
  W-->>B: graph JSON
  B->>B: redraw Cytoscape
```

## 7. Concurrency (REQ-ARG-23)
A delete and an add of a child to the same argument both take the write lock with `BEGIN IMMEDIATE`, so they run one after the other. If the delete runs first, the add finds no target and returns `TARGET_NOT_FOUND`. If the add runs first, the delete finds a child and returns `HAS_CHILDREN`. `ON DELETE RESTRICT` on `nodes.target_id` blocks the delete at database level even if the service check had a bug.

## 8. Error mapping

| Condition | Code [status] | Requirement |
|---|---|---|
| Text empty or longer than 500 after trim | `VALIDATION_ERROR` [422] | ARG-2 |
| Weight not a finite number in [0, 1] | `VALIDATION_ERROR` [422] | ARG-12 |
| Caller not a member | `NOT_FOUND` [404] | ARG-5, ARG-19 (via REQ-DEB-16) |
| Argument or node id not in this debate (edit, delete, weight) | `NOT_FOUND` [404] | ARG-7 to 11 |
| Owner adds an argument | `FORBIDDEN` [403] | ARG-5 |
| Non-author edits or deletes | `FORBIDDEN` [403] | ARG-8 |
| Non-owner member sets a weight | `FORBIDDEN` [403] | ARG-19 |
| Debate closed | `DEBATE_CLOSED` [409] | REQ-DEB-10 |
| Target not in this debate | `TARGET_NOT_FOUND` [404] | ARG-3 |
| Relation not allowed for side and target | `RELATION_NOT_ALLOWED` [422] | ARG-4 |
| Weight sent for the central claim | `CLAIM_WEIGHT_FIXED` [422] | ARG-20 |
| Write would break the tree | `GRAPH_INVALID` [409] | ARG-18 |
| Argument has children | `HAS_CHILDREN` [409] | ARG-10 |
| Debate already has 200 arguments | `LIMIT_REACHED` [409] | ARG-22 |

## 9. Test strategy

| Requirements | Level | Approach |
|---|---|---|
| ARG-4 | Unit | All 12 combinations of `allowed_relation` (6 allowed, 6 rejected) |
| ARG-18 | Unit and integration | `validate_tree` with self-reference, cycle, orphan, two claims; service with a repository stub that returns a corrupted graph raises `GRAPH_INVALID` and commits nothing |
| ARG-6 | Property-based (hypothesis) | Random sequences of add, edit and delete through the service on SQLite in memory; after each step the stored graph passes `validate_tree` |
| ARG-1, 2, 3, 5, 22 | Integration (API) | Boundary texts 0, 500, 501 characters; foreign and unknown target; owner and non-member; 200th and 201st argument |
| ARG-7 to 10 | Integration | Edit changes only text; author checks; delete of a leaf and of a node with a child |
| ARG-23 | Integration (threads) | Delete and add-child in parallel 50 times on a file-based SQLite; exactly one succeeds and the tree stays valid |
| ARG-11 to 13, 19 to 21 | Integration | Weights 0, 0.37, 1 (as integers and decimals); -0.01, 1.01, `"0.5"`, `true`, null, NaN, infinity; claim weight; weight keys absent for a Participant while open and present after close |
| ARG-15 to 17 | End-to-end (Playwright) | Node count is arguments plus one; edge labels present; grayscale screenshot check of labels; empty debate message |

## 10. Risks specific to this feature

| Risk | Mitigation |
|---|---|
| Hebrew labels in the Cytoscape canvas are shown in the wrong order | Spike at the start of task T-11 with mixed Hebrew and numbers; fall back to short labels plus side panel |
| A wide debate (100 direct replies) makes the breadthfirst layout unreadable | The list view stays usable; zoom and pan are on by default in Cytoscape |