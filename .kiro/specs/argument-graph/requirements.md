# Requirements Document: Argument Graph

Version 1.0 | Conventions and the master list of assumptions: `.kiro/specs/README.md`.

## Introduction

This spec covers how participants build the argument graph of a debate and how the facilitator weights it. It covers proposal scope items 3 (arguments and relations), 4 (weights) and 6 (graph display). Business rules come from `domain-rules.md` (BR-n) and are referenced, not repeated.

Out of scope: changing an argument's target or relation after creation (A-7), argument replies as threads, attachments, voting.

## Glossary

- **Debate:** one discussion with one central claim and two teams, in state `OPEN` or `CLOSED` (BR-3, BR-5).
- **Central claim:** the root node of the debate. It has a fixed base weight of 0.5 (BR-11).
- **Argument:** a node written by a Participant. It has text, an author, a side, one target and one relation.
- **Node:** the central claim or an argument.
- **Target:** the node an argument supports or attacks (BR-7).
- **Relation:** `SUPPORT` or `ATTACK`, from an argument to its target.
- **Side:** Pro or Con. An argument's side is its author's team (BR-20).
- **Owner:** the Facilitator who created the debate (BR-2).
- **Member:** the owner or an assigned Participant of the debate.
- **Assigned Participant:** a Participant added to the Pro or Con team of the debate (BR-4).
- **Base weight:** a number in [0, 1] set by the owner for an argument (BR-10).
- **Leaf:** an argument that no other argument targets.
- **Tree:** a graph in which every node except the central claim has exactly one target and a path to the central claim, with no cycles.

## Assumptions used in this spec

- A-3: Base weights are visible to participants only after the debate is closed.
- A-5: A user who is not a member of a debate gets `NOT_FOUND` [404] for it (REQ-DEB-16), never `FORBIDDEN`.
- A-6: The Facilitator does not belong to a team and cannot add arguments.
- A-7: Editing an argument changes its text only.
- A-14: A debate holds at most 200 arguments.
- Mutating requests on a `CLOSED` debate are rejected with `DEBATE_CLOSED` [409] by REQ-DEB-10 and are not repeated here.
- Error precedence for requests that break several rules: `tech.md`, Architecture rules.

## Requirements

### Group 1: Adding arguments

**User Story:** As a Participant, I want to add an argument that supports or attacks the claim or another argument, so that my team's reasoning appears in the debate.

#### REQ-ARG-1 Add argument (Must)

WHILE a debate is `OPEN`, WHEN a Participant assigned to team T submits argument text, an existing target node and a relation type, THE system SHALL create the argument with that Participant as author, side T, and base weight 0.5.

Traces: BR-4, BR-7, BR-10; scope 3

Acceptance criteria:

- The new argument appears in the graph with its author, side and relation.
- Its base weight is 0.5.

#### REQ-ARG-2 Validate argument text (Must)

IF the argument text is empty or longer than 500 characters after trimming, THEN THE system SHALL create no argument and return `VALIDATION_ERROR` [422].

Traces: BR-9

Acceptance criteria: empty text and whitespace-only text are rejected; 500 characters is accepted; 501 characters is rejected.

#### REQ-ARG-3 Validate target (Must)

IF the target node does not exist in the same debate, THEN THE system SHALL create no argument and return `TARGET_NOT_FOUND` [404].

Traces: BR-7

Acceptance criteria: a target id from another debate and a non-existing id are both rejected.

#### REQ-ARG-4 Enforce side and relation rules (Must)

IF the relation type and the target do not follow the allowed combinations below, THEN THE system SHALL create no argument and return `RELATION_NOT_ALLOWED` [422].

| Author side | Target | Allowed relation |
|---|---|---|
| Pro | central claim | SUPPORT |
| Pro | Pro argument | SUPPORT |
| Pro | Con argument | ATTACK |
| Con | central claim | ATTACK |
| Con | Con argument | SUPPORT |
| Con | Pro argument | ATTACK |

Traces: BR-20, BR-15

Acceptance criteria: all 6 allowed combinations succeed; the 6 other combinations (the opposite relation for each row) are rejected.

#### REQ-ARG-5 The owner does not add arguments (Must)

IF the owner of a debate submits an argument to it, THEN THE system SHALL create no argument and return `FORBIDDEN` [403].

Traces: BR-4; A-6

Acceptance criteria:

- The owner's request is rejected with 403.
- A Participant of another debate and an unassigned Participant receive `NOT_FOUND` [404] (REQ-DEB-16), not 403.

#### REQ-ARG-22 Argument limit per debate (Should)

IF a debate already has 200 arguments, THEN THE system SHALL create no further argument and return `LIMIT_REACHED` [409].

Traces: A-14; REQ-NFR-1

Acceptance criteria: the 200th argument is accepted; the 201st is rejected and the count stays 200.

### Group 2: Graph integrity

**User Story:** As a Facilitator, I want the argument graph to always be a valid tree, so that the result can always be calculated.

#### REQ-ARG-6 The graph is a tree (Must)

THE system SHALL keep the argument graph of every debate a tree rooted at its central claim.

Traces: BR-7

Acceptance criteria: after any sequence of accepted add, edit and delete requests (generated in a property-based test), every argument has exactly one target and a path to the central claim, and no cycle exists.

#### REQ-ARG-18 Reject a write that breaks the tree (Must)

IF a write would make a node target itself, target one of its own descendants, or leave a node without a path to the central claim, THEN THE system SHALL change nothing and return `GRAPH_INVALID` [409].

Traces: BR-7

Acceptance criteria: a self-reference, a cycle and an orphan node, each attempted directly on the service layer, are rejected and the stored graph is unchanged.

### Group 3: Editing and deleting

**User Story:** As a Participant, I want to correct or remove my own argument while the debate is open, so that mistakes do not stay in the record.

#### REQ-ARG-7 Edit own argument (Should)

WHILE a debate is `OPEN`, WHEN the author of an argument submits new valid text, THE system SHALL replace the text and leave target, relation, side and weight unchanged.

Traces: BR-8, BR-9; A-7

Acceptance criteria: the text changes; all other fields are identical before and after. Invalid new text is rejected as in REQ-ARG-2.

#### REQ-ARG-8 Only the author edits or deletes (Should)

IF a member other than the author requests to edit or delete an argument, THEN THE system SHALL leave the argument unchanged and return `FORBIDDEN` [403].

Traces: BR-8

Acceptance criteria: edit and delete by another Participant of the same debate and by the owner are rejected with 403; the argument is unchanged.

#### REQ-ARG-9 Delete own leaf argument (Should)

WHILE a debate is `OPEN`, WHEN the author deletes an argument that is a leaf, THE system SHALL delete it.

Traces: BR-8

Acceptance criteria: the argument no longer appears in the graph and the graph is still a valid tree.

#### REQ-ARG-10 Reject deleting an argument with children (Should)

IF another argument supports or attacks the argument being deleted, THEN THE system SHALL keep it and return `HAS_CHILDREN` [409].

Traces: BR-7, BR-8

Acceptance criteria: deleting a node that has one child is rejected; nothing is removed.

#### REQ-ARG-23 Concurrent delete and add (Should)

IF a request deletes an argument while another request adds a child to that same argument, THEN THE system SHALL let exactly one of them succeed, so that either the delete fails with `HAS_CHILDREN` [409] or the add fails with `TARGET_NOT_FOUND` [404].

Traces: BR-7, BR-8; REQ-NFR-6

Acceptance criteria: in a test that runs both requests concurrently 50 times, every run ends with a valid tree and exactly one of the two requests succeeded.

### Group 4: Weights

**User Story:** As a Facilitator, I want to set a base weight for each argument, so that the result reflects how strong I judge each argument to be.

#### REQ-ARG-11 Set base weight (Must)

WHILE a debate is `OPEN`, WHEN its owner submits a number w with 0 <= w <= 1 for an argument of that debate, THE system SHALL store w as the argument's base weight.

Traces: BR-2, BR-10; scope 4

Acceptance criteria: weights 0, 0.37 and 1 are accepted and later returned unchanged.

#### REQ-ARG-12 Reject invalid weight value (Must)

IF the submitted weight is not a finite number in [0, 1], THEN THE system SHALL leave the weight unchanged and return `VALIDATION_ERROR` [422].

Traces: BR-10

Acceptance criteria: -0.01, 1.01, text, empty, NaN and infinity are each rejected; the stored weight is unchanged.

#### REQ-ARG-19 Only the owner sets weights (Must)

IF a member who is not the owner submits a weight, THEN THE system SHALL leave the weight unchanged and return `FORBIDDEN` [403].

Traces: BR-2

Acceptance criteria: an assigned Participant's request is rejected with 403. A Facilitator who is not a member receives `NOT_FOUND` [404] (REQ-DEB-16).

#### REQ-ARG-13 Central claim weight is fixed (Must)

THE system SHALL keep the base weight of the central claim at 0.5.

Traces: BR-11

Acceptance criteria: after any sequence of accepted requests, the central claim's base weight is 0.5.

#### REQ-ARG-20 Reject changing the central claim weight (Must)

IF any user submits a weight for the central claim, THEN THE system SHALL leave it at 0.5 and return `CLAIM_WEIGHT_FIXED` [422].

Traces: BR-11

Acceptance criteria: the owner's request to set the claim weight to 0.8 is rejected and the weight stays 0.5.

#### REQ-ARG-14 Hide weights while open (Should)

WHILE a debate is `OPEN`, THE system SHALL show base weights only to its owner.

Traces: BR-18; legal-privacy.md (Fairness); A-3

Acceptance criteria: an assigned Participant's view of an open debate (HTML and API) contains no weight values.

#### REQ-ARG-21 Show weights after close (Should)

WHILE a debate is `CLOSED`, THE system SHALL show base weights to all its members.

Traces: BR-18; legal-privacy.md (Fairness: surface weights to participants after close); A-3

Acceptance criteria: the same Participant view after close contains the weight of every argument.

### Group 5: Graph display

**User Story:** As a member of a debate, I want to see the arguments as a graph, so that I understand which argument answers which.

#### REQ-ARG-15 Show the argument graph (Must)

WHEN a member opens a debate, THE system SHALL display the central claim as the root and every argument as a node connected to its target, where each node shows its text, author name and side, and each edge shows its relation type.

Traces: BR-7; scope 6

Acceptance criteria: the number of nodes equals the number of arguments plus one; every edge shows its type.

#### REQ-ARG-16 Distinguish support and attack, and sides, without color alone (Must)

THE system SHALL mark support versus attack, and Pro versus Con, with a text label or icon in addition to color.

Traces: ui.md (accessibility)

Acceptance criteria: with the page rendered in grayscale, every edge type and side remains identifiable by label or icon.

#### REQ-ARG-17 Empty graph (Should)

WHILE a debate has no arguments, THE system SHALL show the central claim and a message that no arguments have been added.

Traces: BR-3; ui.md (empty states)

Acceptance criteria: a new debate shows the claim and the message.
