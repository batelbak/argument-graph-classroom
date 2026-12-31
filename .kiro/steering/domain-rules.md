---
inclusion: always
---

# Domain and Business Rules

Rule IDs (BR-n) are referenced from requirements, design, tasks and tests. Do not renumber; add new IDs at the end.

## Debate and roles
- BR-1: Every user has exactly one role, Facilitator or Participant.
- BR-2: Only the Facilitator who created a debate can edit its settings, assign participants, set weights, close it.
- BR-3: A debate has one central claim and exactly two teams, Pro and Con.
- BR-4: A participant belongs to at most one team per debate and can add arguments only for that team.
- BR-5: A debate is in state `OPEN` or `CLOSED`. Closing is irreversible.
- BR-6: In a `CLOSED` debate, no argument, relation, weight or membership can change.

## Graph
- BR-7: Each argument targets exactly one node (the central claim or another argument) and has one relation type, `SUPPORT` or `ATTACK`. The graph is therefore a tree. Cycles are impossible by construction and must be rejected if a request would create one.
- BR-8: An argument can be edited or deleted only by its author and only while the debate is open. Deletion is allowed only if no other argument supports or attacks it (a leaf), so the graph stays a valid tree (BR-7).
- BR-9: Argument text is required, 1 to 500 characters after trimming.
- BR-20: An argument's side is its author's team (BR-4). A Pro argument may only `SUPPORT` the central claim or a Pro argument, or `ATTACK` a Con argument. A Con argument may only `ATTACK` the central claim, `SUPPORT` a Con argument, or `ATTACK` a Pro argument. Any other combination is rejected. This keeps BR-15 consistent: every direct supporter of the claim is Pro and every direct attacker is Con.

## Weights
- BR-10: Base weight is a number in [0, 1]. Default for a new argument is 0.5 until the Facilitator sets it.
- BR-11: Base weight of the central claim is 0.5 (neutral).

## DF-QuAD calculation
Source: Rago, Toni, Aurisicchio, Baroni, "Discontinuity-Free Decision Support with Quantitative Argumentation Debates", KR 2016. Cite it in README and slides.

For a node with base weight v0, attacker strengths A = {a1..an}, supporter strengths S = {s1..sm}:
- BR-12: Aggregation of a set is the probabilistic sum: `F(empty) = 0`, `F(x1..xk) = F(x1..x(k-1)) + xk - F(x1..x(k-1)) * xk`. Result is independent of order.
- BR-13: Let `va = F(A)`, `vs = F(S)`.
  - If `va >= vs`: `sigma = v0 - v0 * (va - vs)`
  - Else: `sigma = v0 + (1 - v0) * (vs - va)`
- BR-14: Strengths are computed bottom-up from leaves. A leaf has `sigma = v0`.
- BR-15: The central claim strength is `sigma(claim)`. Supporters of the claim are the Pro side, attackers are the Con side.
  - `sigma > 0.5 + 1e-9`: Pro wins. `sigma < 0.5 - 1e-9`: Con wins. Otherwise: tie.
- BR-16: The result screen lists, for the central claim, each direct child with its strength and the change it causes, and allows drilling down to deeper levels. Participants see which of their own arguments stayed strong or were weakened and which arguments attacked them.
- BR-17: The calculation is a pure function of the stored debate. It never reads the clock, randomness, or the user.

## Result publication
- BR-18: The result is visible to participants only after the Facilitator closes the debate. Before closing, the Facilitator may preview it.
- BR-19: On close, the computed result is stored with the debate so later code changes do not alter historical results.
