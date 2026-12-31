---
inclusion: always
---

# Legal, Privacy and Compliance Constraints

This is an engineering checklist for a course project, not legal advice. Do not state or imply legal compliance or certification in the README, UI or slides.

## Personal data
- Collected: display name, email (for login), password hash, role, team membership, authored argument text. Nothing else.
- Do not collect national ID, phone, location, or analytics/tracking identifiers.
- Argument text is user-generated and may contain personal opinions. Treat it as personal data.
- In this project the system runs only with synthetic data (see Retention). Israel's Privacy Protection Law, 1981 may apply if it is used with real students; such use is outside the project scope and requires checking its obligations (e.g. database registration, consent notice) first.
- Registration shows a short notice: what is stored, who sees it (facilitator and debate participants), how long it is kept, and who to contact.

## Visibility
- Open debate: visible only to its facilitator and assigned participants.
- Closed debate: visible to the same people. No public access in scope.

## Retention
- Debates and accounts are kept until the end of the course semester and then deleted. Arguments are part of the debate record: they can be deleted only as BR-8 allows and cannot be changed after the debate closes (BR-6). The registration notice tells users this before they take part. Store only what the scope needs, and document this policy in the README.
- Demo and test data must be synthetic. Never commit real student names, emails or debates.

## Fairness and transparency
- The result is a computation over facilitator-set weights, not an objective judgment. The result screen must say so and show the weights and formula inputs used.
- The facilitator's weighting power is a known bias risk; surface weights to participants after close.

## Intellectual property and licensing
- Cite the DF-QuAD paper (Rago et al., KR 2016) wherever the method is described.
- Third-party code and assets: record license and attribution in `THIRD_PARTY.md`. No code copied from sources with unclear or incompatible licenses.
- Disclose AI assistance (Kiro) in the README. The team remains responsible for correctness of generated content.
- The repository is released under the MIT license.

## Secrets
- No credentials, tokens or personal data in the repository, MCP config, screenshots, logs or slides.
