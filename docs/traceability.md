# Traceability Matrix

Links each requirement to business rules, design, tasks and tests (REQ-NFR-31). Requirement and BR columns are filled from the specs; design, task and test columns are filled as those artifacts are created.

Status: requirements v1.1, design v1.0, tasks v1.0 (beta, 2026-12-31). The Tests column is filled by `scripts/check_traceability.py --write` from the test names (`test_req_<area>_<n>`).

| Requirement | Title | Priority | Spec | Business rules | Design section | Tasks | Tests |
|---|---|---|---|---|---|---|---|
| REQ-ARG-1 | Add argument | Must | `argument-graph` | BR-4, BR-7, BR-10 | argument-graph §4, §5.1, §6 | T-8 | `test_arguments`, `test_pages` |
| REQ-ARG-2 | Validate argument text | Must | `argument-graph` | BR-9 | argument-graph §4, §5.1, §6 | T-8 | `test_arguments` |
| REQ-ARG-3 | Validate target | Must | `argument-graph` | BR-7 | argument-graph §4, §5.1, §6 | T-8 | `test_arguments` |
| REQ-ARG-4 | Enforce side and relation rules | Must | `argument-graph` | BR-20, BR-15 | argument-graph §3.1, §4 | T-4, T-8 | `test_arguments`, `test_tree_rules` |
| REQ-ARG-5 | The owner does not add arguments | Must | `argument-graph` | BR-4 | argument-graph §4, §5.1, §6 | T-8 | `test_arguments` |
| REQ-ARG-6 | The graph is a tree | Must | `argument-graph` | BR-7 | argument-graph §3.2 | T-4, T-8 | `test_tree_rules` |
| REQ-ARG-7 | Edit own argument | Should | `argument-graph` | BR-8, BR-9 | argument-graph §4 | T-8 | `test_arguments` |
| REQ-ARG-8 | Only the author edits or deletes | Should | `argument-graph` | BR-8 | argument-graph §4 | T-8 | `test_arguments` |
| REQ-ARG-9 | Delete own leaf argument | Should | `argument-graph` | BR-8 | argument-graph §4 | T-8 | `test_arguments` |
| REQ-ARG-10 | Reject deleting an argument with children | Should | `argument-graph` | BR-7, BR-8 | argument-graph §4 | T-8 | `test_arguments` |
| REQ-ARG-11 | Set base weight | Must | `argument-graph` | BR-2, BR-10 | argument-graph §4, §5.1 | T-9 | `test_arguments` |
| REQ-ARG-12 | Reject invalid weight value | Must | `argument-graph` | BR-10 | argument-graph §4, §5.1 | T-9 | `test_arguments` |
| REQ-ARG-13 | Central claim weight is fixed | Must | `argument-graph` | BR-11 | argument-graph §4, §5.1 | T-9 | `test_arguments` |
| REQ-ARG-14 | Hide weights while open | Should | `argument-graph` | BR-18 | argument-graph §5.2 | T-9 | `test_arguments` |
| REQ-ARG-15 | Show the argument graph | Must | `argument-graph` | BR-7 | argument-graph §5.3, §5.4 | T-11 | `test_arguments`, `test_pages` |
| REQ-ARG-16 | Distinguish support and attack, and sides, without color alone | Must | `argument-graph` | - | argument-graph §5.3, §5.4 | T-11 | `test_quality` |
| REQ-ARG-17 | Empty graph | Should | `argument-graph` | BR-3 | argument-graph §5.3, §5.4 | T-11 | `test_arguments` |
| REQ-ARG-18 | Reject a write that breaks the tree | Must | `argument-graph` | BR-7 | argument-graph §3.2 | T-4, T-8 | `test_dfquad`, `test_tree_rules` |
| REQ-ARG-19 | Only the owner sets weights | Must | `argument-graph` | BR-2 | argument-graph §4, §5.1 | T-9 | `test_arguments` |
| REQ-ARG-20 | Reject changing the central claim weight | Must | `argument-graph` | BR-11 | argument-graph §4, §5.1 | T-9 | `test_arguments` |
| REQ-ARG-21 | Show weights after close | Should | `argument-graph` | BR-18 | argument-graph §5.2 | T-9 | `test_arguments` |
| REQ-ARG-22 | Argument limit per debate | Should | `argument-graph` | - | argument-graph §4, §5.1, §6 | T-8 | `test_arguments` |
| REQ-ARG-23 | Concurrent delete and add | Should | `argument-graph` | BR-7, BR-8 | argument-graph §7; system-design §5 | T-8 | |
| REQ-AUTH-1 | Register | Must | `auth-and-debates` | BR-1 | auth-and-debates §3.2, §3.3, §4.1 | T-5 | `test_auth` |
| REQ-AUTH-2 | Reject invalid registration | Must | `auth-and-debates` | BR-1 | auth-and-debates §3.2, §3.3, §4.1 | T-5 | `test_auth` |
| REQ-AUTH-3 | Privacy notice | Must | `auth-and-debates` | - | auth-and-debates §4.2 | T-5 | `test_auth` |
| REQ-AUTH-4 | Log in | Must | `auth-and-debates` | - | auth-and-debates §4.1, §4.5 | T-5 | `test_auth` |
| REQ-AUTH-5 | Reject failed login | Must | `auth-and-debates` | - | auth-and-debates §4.1, §4.5 | T-5 | `test_auth` |
| REQ-AUTH-6 | Throttle login attempts | Should | `auth-and-debates` | - | auth-and-debates §4.1, §4.5; system-design §4.1, D-14 | T-5 | `test_auth` |
| REQ-AUTH-7 | Log out | Must | `auth-and-debates` | - | auth-and-debates §4.1, §5.2 | T-5 | `test_auth` |
| REQ-AUTH-8 | Session expiry | Should | `auth-and-debates` | - | auth-and-debates §4.1, §5.2 | T-5 | `test_auth` |
| REQ-AUTH-9 | Require login | Must | `auth-and-debates` | BR-2 | auth-and-debates §3.1; system-design §4.1 | T-5 | `test_auth` |
| REQ-AUTH-10 | Email is case-insensitive | Must | `auth-and-debates` | - | auth-and-debates §3.2, §3.3, §4.1 | T-5 | `test_auth` |
| REQ-AUTH-11 | Throttle registration | Should | `auth-and-debates` | - | auth-and-debates §4.1, §4.5; system-design §4.1, D-14 | T-5 | `test_auth` |
| REQ-CALC-1 | Aggregate strengths | Must | `dfquad-result` | BR-12 | dfquad-result §3 | T-3 | `test_dfquad` |
| REQ-CALC-2 | Compute node strength | Must | `dfquad-result` | BR-13 | dfquad-result §3 | T-3 | `test_dfquad` |
| REQ-CALC-3 | Compute bottom-up | Must | `dfquad-result` | BR-14 | dfquad-result §3 | T-3 | `test_dfquad`, `test_scenario_chain`, `test_scenario_con_attacked_by_pro`, `test_scenario_mixed_sides` |
| REQ-CALC-4 | Decide the winner | Must | `dfquad-result` | BR-15 | dfquad-result §3 | T-3 | `test_dfquad`, `test_scenario_chain`, `test_scenario_con_attacked_by_pro`, `test_scenario_mixed_sides` |
| REQ-CALC-5 | Empty debate | Should | `dfquad-result` | BR-11, BR-15 | dfquad-result §3 | T-3 | `test_dfquad` |
| REQ-CALC-6 | Deterministic calculation | Must | `dfquad-result` | BR-17 | dfquad-result §3 | T-3 | `test_dfquad`, `test_scenario_chain`, `test_scenario_con_attacked_by_pro`, `test_scenario_mixed_sides` |
| REQ-CALC-7 | Owner preview | Should | `dfquad-result` | BR-18, BR-19 | dfquad-result §4 | T-10 | `test_results` |
| REQ-CALC-8 | Hide result from participants until close | Must | `dfquad-result` | BR-18 | dfquad-result §4 | T-10 | `test_results` |
| REQ-CALC-9 | Store the result on close | Must | `dfquad-result` | BR-19 | dfquad-result §4 | T-10 | `test_results` |
| REQ-CALC-10 | Result screen | Must | `dfquad-result` | BR-16 | dfquad-result §5, §6 | T-12 | `test_results` |
| REQ-CALC-11 | Impact of an argument | Must | `dfquad-result` | BR-16 | dfquad-result §3.2, §3.3 | T-3 | `test_dfquad`, `test_results`, `test_scenario_chain`, `test_scenario_con_attacked_by_pro`, `test_scenario_mixed_sides` |
| REQ-CALC-12 | Feedback for participants | Should | `dfquad-result` | BR-16 | dfquad-result §5, §6 | T-12 | `test_results` |
| REQ-CALC-13 | Transparency statement | Must | `dfquad-result` | - | dfquad-result §5, §6 | T-12 | `test_results` |
| REQ-CALC-14 | Show stored values for a closed debate | Must | `dfquad-result` | BR-19 | dfquad-result §4 | T-10 | `test_results` |
| REQ-DEB-1 | Create debate | Must | `auth-and-debates` | BR-3, BR-5, BR-11 | auth-and-debates §4.3 | T-7 | `test_debates` |
| REQ-DEB-2 | Reject invalid debate values | Must | `auth-and-debates` | - | auth-and-debates §3.3 | T-7 | `test_debates` |
| REQ-DEB-3 | Assign participant to a team | Must | `auth-and-debates` | BR-2, BR-4 | auth-and-debates §4.3 | T-7 | `test_debates`, `test_pages` |
| REQ-DEB-4 | Reject unknown participant | Must | `auth-and-debates` | BR-1, BR-4 | auth-and-debates §4.3 | T-7 | `test_debates` |
| REQ-DEB-5 | List debates | Must | `auth-and-debates` | - | auth-and-debates §4.3 | T-7 | `test_debates` |
| REQ-DEB-6 | Members only | Must | `auth-and-debates` | - | auth-and-debates §4.3; system-design §1.3 | T-7 | `test_quality` |
| REQ-DEB-7 | Close debate | Must | `auth-and-debates` | BR-5, BR-19 | auth-and-debates §4.4; system-design §5 | T-10 | `test_debates` |
| REQ-DEB-8 | Confirm before closing | Must | `auth-and-debates` | BR-5, BR-18 | auth-and-debates §4.4; system-design §5 | T-10 | `test_quality` |
| REQ-DEB-9 | Closing failure keeps the debate open | Must | `auth-and-debates` | BR-5, BR-19 | auth-and-debates §4.4; system-design §5 | T-10 | `test_debates` |
| REQ-DEB-10 | Closed debate is read-only | Must | `auth-and-debates` | BR-5, BR-6 | auth-and-debates §5.1, §6 | T-10 | `test_debates` |
| REQ-DEB-11 | View a closed debate | Must | `auth-and-debates` | BR-19 | auth-and-debates §4.3 | T-10 | `test_debates` |
| REQ-DEB-12 | Concurrent write during close | Should | `auth-and-debates` | BR-6, BR-19 | auth-and-debates §4.4; system-design §5 | T-10 | `test_debates` |
| REQ-DEB-13 | Only Facilitators create debates | Must | `auth-and-debates` | BR-1, BR-2 | auth-and-debates §3.2, §6 | T-7 | `test_debates` |
| REQ-DEB-14 | Reject double assignment | Must | `auth-and-debates` | BR-4 | auth-and-debates §4.3 | T-7 | `test_debates` |
| REQ-DEB-15 | Owner-only actions | Must | `auth-and-debates` | BR-2 | auth-and-debates §4.3 | T-7 | `test_debates` |
| REQ-DEB-16 | Non-members get not found | Must | `auth-and-debates` | - | auth-and-debates §4.3; system-design §1.3 | T-7 | `test_debates` |
| REQ-DEB-17 | Filter the debate list | Should | `auth-and-debates` | - | auth-and-debates §4.3 | T-7 | `test_debates` |
| REQ-MCP-1 | Exposed tools | Must | `mcp-debate-graph` | - | mcp-debate-graph §4 | T-13 | `test_mcp_server` |
| REQ-MCP-2 | Use the API only | Must | `mcp-debate-graph` | BR-2, BR-6 | mcp-debate-graph §2; system-design D-9 | T-13 | `test_mcp_server` |
| REQ-MCP-3 | Credentials from the environment | Must | `mcp-debate-graph` | - | mcp-debate-graph §3 | T-13 | `test_quality` |
| REQ-MCP-4 | Development environment only | Must | `mcp-debate-graph` | - | mcp-debate-graph §3 | T-13 | `test_mcp_server` |
| REQ-MCP-5 | Validate tool input | Must | `mcp-debate-graph` | BR-9 | mcp-debate-graph §4 | T-13 | `test_mcp_server` |
| REQ-MCP-6 | Add arguments as the demo account of the requested side | Must | `mcp-debate-graph` | BR-4, BR-6, BR-20 | mcp-debate-graph §4; system-design D-10 | T-13 | `test_mcp_server` |
| REQ-MCP-7 | Strengths come from the application | Must | `mcp-debate-graph` | BR-12, BR-13, BR-17 | mcp-debate-graph §4 | T-13 | `test_mcp_server` |
| REQ-MCP-8 | Find unattacked arguments | Should | `mcp-debate-graph` | - | mcp-debate-graph §4 | T-13 | `test_mcp_server` |
| REQ-MCP-9 | Treat argument text as untrusted data | Must | `mcp-debate-graph` | - | mcp-debate-graph §5 | T-13 | `test_mcp_server` |
| REQ-MCP-10 | Safe error reporting | Must | `mcp-debate-graph` | - | mcp-debate-graph §6 | T-13 | `test_mcp_server` |
| REQ-MCP-11 | Call log as evidence | Should | `mcp-debate-graph` | - | mcp-debate-graph §7 | T-13 | `test_mcp_server` |
| REQ-MCP-12 | Missing configuration | Must | `mcp-debate-graph` | - | mcp-debate-graph §3 | T-13 | `test_mcp_server` |
| REQ-MCP-13 | API timeout | Should | `mcp-debate-graph` | - | mcp-debate-graph §6 | T-13 | `test_mcp_server` |
| REQ-MCP-14 | Read as the owner account | Must | `mcp-debate-graph` | BR-2, BR-18 | mcp-debate-graph §4; system-design D-10 | T-13 | `test_mcp_server` |
| REQ-NFR-1 | Result calculation time | Must | `non-functional` | - | non-functional §2 | T-14 | `test_quality` |
| REQ-NFR-2 | Graph rendering time | Must | `non-functional` | - | non-functional §2 | T-11, T-14 | |
| REQ-NFR-3 | Page response time | Should | `non-functional` | - | non-functional §2 | T-14 | |
| REQ-NFR-4 | Reproducible results | Must | `non-functional` | BR-17 | non-functional §2 | T-14 | |
| REQ-NFR-5 | Invalid input never causes a server error | Must | `non-functional` | - | non-functional §2 | T-1 | `test_security` |
| REQ-NFR-6 | Consistent writes | Must | `non-functional` | BR-5, BR-19 | non-functional §2 | T-2 | `test_quality` |
| REQ-NFR-7 | Password storage | Must | `non-functional` | - | non-functional §2 | T-5 | `test_security` |
| REQ-NFR-8 | Session cookie flags | Must | `non-functional` | - | non-functional §2 | T-5 | `test_security` |
| REQ-NFR-9 | Authorization on every request | Must | `non-functional` | BR-1, BR-6 | non-functional §2, §3 | T-14 | `test_quality` |
| REQ-NFR-10 | Safe rendering of user text | Must | `non-functional` | - | non-functional §2 | T-14 | `test_security` |
| REQ-NFR-11 | No SQL built from user input | Must | `non-functional` | - | non-functional §2 | T-14 | `test_security` |
| REQ-NFR-12 | No secrets in the repository | Must | `non-functional` | - | non-functional §2 | T-14 | `test_quality` |
| REQ-NFR-13 | Minimal personal data | Must | `non-functional` | - | non-functional §2 | T-14 | `test_quality` |
| REQ-NFR-14 | Synthetic data only | Must | `non-functional` | - | non-functional §2 | T-14, T-15 | |
| REQ-NFR-15 | English and left-to-right | Must | `non-functional` | - | non-functional §2 | T-6 | `test_security` |
| REQ-NFR-16 | Responsive layout | Should | `non-functional` | - | non-functional §2 | T-6 | |
| REQ-NFR-17 | Contrast and keyboard access | Must | `non-functional` | - | non-functional §2 | T-11, T-14 | |
| REQ-NFR-18 | Clear states | Should | `non-functional` | - | non-functional §2 | T-6 | |
| REQ-NFR-19 | Test coverage of requirements | Must | `non-functional` | - | non-functional §2, §4 | T-14 | |
| REQ-NFR-20 | Reproducible setup | Must | `non-functional` | - | non-functional §2 | T-1, T-15, T-16 | |
| REQ-NFR-21 | Supported platforms | Should | `non-functional` | - | non-functional §2 | T-14 | |
| REQ-NFR-22 | Dependency and license record | Must | `non-functional` | - | non-functional §2 | T-14 | `test_quality` |
| REQ-NFR-23 | Data retention | Should | `non-functional` | - | non-functional §2 | T-15 | `test_cli` |
| REQ-NFR-24 | Secure cookie over HTTPS | Should | `non-functional` | - | non-functional §2 | T-5, T-16 | `test_security` |
| REQ-NFR-25 | CSRF protection | Must | `non-functional` | - | non-functional §2 | T-5 | `test_security` |
| REQ-NFR-26 | No secrets in logs | Must | `non-functional` | - | non-functional §2 | T-5 | `test_security` |
| REQ-NFR-27 | No tracking | Must | `non-functional` | - | non-functional §2 | T-14 | `test_security` |
| REQ-NFR-28 | Database unavailable | Must | `non-functional` | - | non-functional §2 | T-2 | `test_security` |
| REQ-NFR-29 | Oversized request | Should | `non-functional` | - | non-functional §2 | T-1 | `test_security` |
| REQ-NFR-30 | Error precedence | Must | `non-functional` | - | non-functional §2 | T-1 | `test_security` |
| REQ-NFR-31 | Traceability record | Must | `non-functional` | - | non-functional §2, §4 | T-14 | `test_quality` |
