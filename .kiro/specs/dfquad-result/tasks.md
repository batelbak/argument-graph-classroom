# Tasks: DF-QuAD Result

Version 1.0 (beta, 2026-12-31). Task IDs follow `system-design.md` section 10.

- [x] 1. T-3 DF-QuAD engine in `app/domain/dfquad.py`
  - Iterative post-order, children in id order, impact per argument, winner with tolerance 1e-9
  - Hand-computed examples, property tests (hypothesis), and the three Skill scenarios pass
  - _Requirements: REQ-CALC-1 to 6, REQ-CALC-11_
  - [ ] 1.1 Compare BR-12, BR-13 and the citation with the paper by hand and record the result in `docs/retrospective.md` (`system-design.md` section 8, item 8)
- [x] 2. T-10 Result service: owner preview, stored snapshot on close, values never recalculated
  - _Requirements: REQ-CALC-7 to 9, REQ-CALC-14_
- [x] 3. T-12 Result screen: winner, explanation tree with impacts, participant feedback, transparency statement
  - _Requirements: REQ-CALC-10, REQ-CALC-12, REQ-CALC-13_