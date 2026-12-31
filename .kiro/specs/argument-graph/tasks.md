# Tasks: Argument Graph

Version 1.0 (beta, 2026-12-31). Task IDs follow `system-design.md` section 10.

- [x] 1. T-4 Tree validation and the BR-20 relation rule in `app/domain/`
  - _Requirements: REQ-ARG-4, REQ-ARG-6, REQ-ARG-18_
- [x] 2. T-8 Arguments: add, edit text, delete leaf, 200 limit
  - All checks run before the insert, in the order of `tech.md`
  - _Requirements: REQ-ARG-1 to 10, REQ-ARG-18, REQ-ARG-22_
  - [ ] 2.1 Concurrency test for delete and add-child (REQ-ARG-23); the behavior is designed (`BEGIN IMMEDIATE`, `ON DELETE RESTRICT`) but not tested yet
  - [ ] 2.2 Confirmation before deleting an argument (`ui.md`: destructive actions)
- [x] 3. T-9 Weights and weight visibility
  - _Requirements: REQ-ARG-11 to 14, REQ-ARG-19 to 21_
- [x] 4. T-11 Graph view: Cytoscape.js page and accessible nested list
  - _Requirements: REQ-ARG-15 to 17_
  - [ ] 4.1 Check the graph in Chrome, Firefox and Edge (short labels P1/C1 with the full text in the key are done)
  - [ ] 4.2 Playwright test: 100-argument graph under 2 seconds (REQ-NFR-2)