# Requirements Document: DF-QuAD Result

Version 1.0 | Conventions and the master list of assumptions: `.kiro/specs/README.md`.

## Introduction
This spec covers the calculation of argument strengths with DF-QuAD, the decision of the winning side, and the result screen that explains the outcome. It covers proposal scope items 5 (calculation and decision) and 6 (result screen with explanation). The formulas are defined in `domain-rules.md` (BR-12 to BR-17) and are not repeated here. The numeric examples below were computed by hand from those formulas and are the first test cases.

Out of scope: alternative semantics, per-user weights, exporting the result.

## Glossary
- **Node:** the central claim or an argument of a debate.
- **Base weight (v0):** the weight of a node before calculation, in [0, 1] (BR-10, BR-11).
- **Attackers / supporters of a node:** the arguments whose relation to that node is `ATTACK` / `SUPPORT`.
- **Aggregate F:** the probabilistic sum of a set of strengths (BR-12).
- **Strength (sigma):** the value of a node after calculation, in [0, 1] (BR-13).
- **Leaf:** a node with no attackers and no supporters.
- **Claim strength:** the strength of the central claim (BR-15).
- **Winner:** `PRO`, `CON` or `TIE`, decided from the claim strength (BR-15).
- **Impact:** the change an argument causes in its target's strength (REQ-CALC-11).
- **Result:** winner, claim strength, and base weight and strength of every node.
- **Preview:** a result calculated for the owner of an `OPEN` debate and not stored.
- **Owner / Member:** the Facilitator who created the debate / the owner or an assigned Participant.
- **Tolerance:** two numbers are equal if they differ by at most 1e-9.

## Assumptions used in this spec
- A-3: Weights and strengths are visible to participants only after the debate is closed.
- A-4: "The change a child causes" (BR-16) is the impact defined in REQ-CALC-11.
- A-5: Non-members get `NOT_FOUND` [404] for every result request (REQ-DEB-16).
- Error precedence for requests that break several rules: `tech.md`, Architecture rules.

## Requirements

### Group 1: Calculation
**User Story:** As a Facilitator, I want the system to calculate every argument's strength with a known, deterministic method, so that the decision is reproducible and not based on my general impression.

#### REQ-CALC-1 Aggregate strengths (Must)
THE system SHALL aggregate a set of strengths with the probabilistic sum, where the aggregate of an empty set is 0.
Traces: BR-12; scope 5
Acceptance criteria:
- F({}) = 0.
- F({0.5}) = 0.5.
- F({0.5, 0.5}) = 0.75.
- F({0.2, 0.5, 0.5}) = 0.8, and every order of the same values gives the same result.
- Results are always in [0, 1].

#### REQ-CALC-2 Compute node strength (Must)
THE system SHALL compute the strength of a node from its base weight v0, the aggregate va of its attackers' strengths and the aggregate vs of its supporters' strengths: if va >= vs then v0 - v0*(va - vs), otherwise v0 + (1 - v0)*(vs - va).
Traces: BR-13; scope 5
Acceptance criteria (v0; attackers; supporters; expected strength), within tolerance:
- 0.5; none; none; 0.5
- 0.5; {0.5}; none; 0.25
- 0.5; none; {0.5}; 0.75
- 0.8; {0.6}; {0.6}; 0.8
- 0.5; {0.5, 0.5}; {0.5}; 0.375
- 0.4; {0.2}; {0.5, 0.5}; 0.73

#### REQ-CALC-3 Compute bottom-up (Must)
THE system SHALL compute strengths from the leaves to the central claim, where a leaf has strength equal to its base weight.
Traces: BR-14
Acceptance criteria:
- A leaf with base weight 0.8 has strength 0.8.
- Chain example: the claim (0.5) is supported by B (0.6); B is attacked by L (0.8). Strength of L = 0.8, B = 0.12, claim = 0.56.
- A chain of 1000 nested arguments is computed without a stack overflow error.

#### REQ-CALC-4 Decide the winner (Must)
THE system SHALL declare `PRO` the winner when the claim strength is greater than 0.5 + 1e-9, `CON` when it is less than 0.5 - 1e-9, and `TIE` otherwise.
Traces: BR-15; scope 5
Acceptance criteria: 0.51 gives `PRO`; 0.49 gives `CON`; 0.5 gives `TIE`; 0.5000000005 gives `TIE`.

#### REQ-CALC-5 Empty debate (Should)
WHILE a debate has no arguments, THE system SHALL compute a claim strength of 0.5 and the winner `TIE`.
Traces: BR-11, BR-15
Acceptance criteria: a debate with only the central claim returns 0.5 and `TIE`.

#### REQ-CALC-6 Deterministic calculation (Must)
THE system SHALL return identical results, within tolerance, for the same stored debate, independent of the order in which arguments were created or read, and the calculation SHALL NOT use the clock, randomness, the current user or any I/O.
Traces: BR-17
Acceptance criteria: the same debate calculated 100 times with shuffled argument order returns the same values; the calculation module imports no I/O library (checked by the `domain/` import-rule test).

### Group 2: Publishing and storing
**User Story:** As a Facilitator, I want to preview the result privately and publish it only when I close the debate, so that participants are not influenced before the debate ends.

#### REQ-CALC-7 Owner preview (Should)
WHILE a debate is `OPEN`, WHEN its owner requests a preview, THE system SHALL calculate and show the current result without storing it.
Traces: BR-18, BR-19
Acceptance criteria: the preview shows the current values; after the preview no result is stored for the debate.

#### REQ-CALC-8 Hide result from participants until close (Must)
WHILE a debate is `OPEN`, IF an assigned Participant requests its result or a preview, THEN THE system SHALL deny it with `RESULT_NOT_PUBLISHED` [403].
Traces: BR-18
Acceptance criteria: the API and the page both deny; the same request after close succeeds.

#### REQ-CALC-9 Store the result on close (Must)
WHEN a debate is closed, THE system SHALL store the winner, the claim strength, and for every node its base weight and its strength.
Traces: BR-19
Acceptance criteria: after close, the stored values equal a fresh calculation on the stored graph.

#### REQ-CALC-14 Show stored values for a closed debate (Must)
WHILE a debate is `CLOSED`, THE system SHALL show on its result screen the stored values and SHALL NOT recalculate them.
Traces: BR-19
Acceptance criteria: with the calculation function replaced by one returning different numbers after close, the closed debate still shows the stored numbers.

### Group 3: Explanation
**User Story:** As a member of a debate, I want to see why one side won and how each argument affected the outcome, so that I can learn from the result.

#### REQ-CALC-10 Result screen (Must)
WHEN a member opens the result of a closed debate, or the owner opens a preview, THE system SHALL show the winner, the claim strength with 3 decimals, and for each direct child of the central claim its text, side, base weight, strength and impact, and SHALL let the user expand any argument to see its own children with the same fields.
Traces: BR-16; scope 6
Acceptance criteria: all direct children are listed; expanding a child shows its children with the same fields.

#### REQ-CALC-11 Impact of an argument (Must)
THE system SHALL define the impact of an argument c on its target p as strength(p) minus the strength p would have if c were removed from p's attackers or supporters and nothing else changed.
Traces: BR-16; A-4
Acceptance criteria: in the chain example of REQ-CALC-3, the impact of B on the claim is 0.56 - 0.5 = +0.06, and the impact of L on B is 0.12 - 0.6 = -0.48.

#### REQ-CALC-12 Feedback for participants (Should)
WHEN an assigned Participant opens the result of a closed debate, THE system SHALL show for each of their own arguments whether it was strengthened (strength > base weight), weakened (strength < base weight) or unchanged (equal within tolerance), and the text and strength of each argument that attacks it.
Traces: BR-16; scope 6
Acceptance criteria: in the chain example, B is shown as weakened (0.12 < 0.6) and L is listed as its attacker.

#### REQ-CALC-13 Transparency statement (Must)
THE system SHALL show on every result screen a statement that the result is a computation over weights set by the facilitator and not an objective judgment, the weights used, and the name of the method DF-QuAD with the citation given in `domain-rules.md`.
Traces: legal-privacy.md (Fairness, Intellectual property)
Acceptance criteria: the statement, the weights and the citation are present on the result screen of a closed debate and of a preview.
