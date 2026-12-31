# Tasks: Non-Functional

Version 1.0 (beta, 2026-12-31). Task IDs T-14 and T-16 in `system-design.md` section 10.

- [x] 1. Security and privacy checks in the test suite: escaping, parameterized SQL, cookie flags, CSRF, body limit, error precedence, database unavailable, no secrets or client IP in logs, personal-data columns, authorization matrix (subset of endpoints)
  - _Requirements: REQ-NFR-5 to 13, REQ-NFR-15, REQ-NFR-25 to 30_
- [x] 2. Performance of the engine with 200 arguments (deep and wide), marker `perf`
  - _Requirements: REQ-NFR-1_
- [x] 3. Traceability script `scripts/check_traceability.py` and the Tests column of `docs/traceability.md`
  - _Requirements: REQ-NFR-31_
- [x] 4. `THIRD_PARTY.md` and `LICENSE`, checked by a test
  - _Requirements: REQ-NFR-22_
- [ ] 5. Playwright end-to-end tests: journey, 1280 and 360 px layout, graph time, no external requests
  - _Requirements: REQ-NFR-2, REQ-NFR-16, REQ-NFR-18, REQ-NFR-27_
- [ ] 6. Accessibility scan (axe) of the main pages and a keyboard-only test of the close dialog
  - _Requirements: REQ-NFR-17_
- [ ] 7. Load script, 20 users, 95th percentile under 500 ms
  - _Requirements: REQ-NFR-3_
- [ ] 8. Enforce the coverage limits in CI (`pytest --cov`, 95% for `app/domain`, 80% overall); measured on 2026-12-31: 87% overall, 99% in `app/domain`
  - _Requirements: REQ-NFR-19_
- [ ] 9. CI on Windows and Ubuntu (lint, tests, secret scan, `pip-audit`); the Git repository and the GitHub remote exist since 2026-12-31
  - _Requirements: REQ-NFR-4, REQ-NFR-12, REQ-NFR-20, REQ-NFR-21_
- [ ] 10. Kiro hooks: lint on save, traceability check, diagram export (`non-functional/design.md` section 7)
- [ ] 11. T-16 Demo deployment: `Dockerfile`, host, HTTPS, proxy settings (`system-design.md` section 11)
  - _Requirements: REQ-NFR-20, REQ-NFR-24_
- [ ] 12. Clean-machine setup check by a team member who did not write the README (REQ-NFR-20) and review of demo data (REQ-NFR-14)