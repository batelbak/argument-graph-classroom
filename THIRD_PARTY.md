# Third-party components

Versions are the ones resolved in `uv.lock` on 2026-12-31. Licenses were read from the installed package metadata and, for the browser libraries, from the license file shipped with the release (`app/static/vendor/`). The project itself is MIT (`LICENSE`).

## Runtime (Python)

| Package | Version | License | Use |
|---|---|---|---|
| fastapi | 0.170.8 | MIT | Web framework |
| starlette | 1.11.2 | BSD-3-Clause | ASGI toolkit used by FastAPI |
| uvicorn | 0.58.0 | BSD-3-Clause | ASGI server |
| pydantic | 2.14.4 | MIT | Input validation |
| pydantic-settings | 2.16.4 | MIT | Settings from the environment |
| sqlalchemy | 2.1.10 | MIT | Database access |
| alembic | 1.20.1 | MIT | Schema migrations |
| jinja2 | 3.1.6 | BSD-3-Clause | HTML templates |
| python-multipart | 0.0.37 | Apache-2.0 | Form parsing |
| argon2-cffi | 25.1.0 | MIT | Password hashing (argon2id) |
| httpx | 0.29.0 | BSD-3-Clause | MCP server API client, tests |
| mcp | 1.30.0 | MIT | MCP Python SDK (pinned below 2) |

## Browser (vendored, not loaded from a CDN)

| Library | Version | License | File |
|---|---|---|---|
| Cytoscape.js | 3.30.4 | MIT | `app/static/vendor/cytoscape-3.30.4.min.js` (+ `cytoscape-LICENSE.txt`) |
| htmx | 2.0.4 | 0BSD | `app/static/vendor/htmx-2.0.4.min.js` (+ `htmx-LICENSE.txt`); vendored, not used by the beta pages yet |

## Development only (not shipped with the app)

| Package | Version | License | Use |
|---|---|---|---|
| pytest | 9.2.0 | MIT | Tests |
| pytest-cov | 7.1.0 | MIT | Coverage |
| hypothesis | 6.179.0 | MPL-2.0 | Property-based tests; accepted as an unmodified development tool (`tech.md`) |
| ruff | 0.17.8 | MIT | Lint and format |
| uv | 0.14.0 | MIT OR Apache-2.0 | Package manager |

Transitive dependencies are listed with exact versions in `uv.lock`.

## Method and AI assistance
- DF-QuAD: Rago, Toni, Aurisicchio, Baroni. Discontinuity-Free Decision Support with Quantitative Argumentation Debates. KR 2016. The implementation in `app/domain/dfquad.py` is written by the team from `domain-rules.md` BR-12 to BR-17; no code was copied from other sources.
- Code, tests and documents were written with AI assistance (Kiro). The team reviews and is responsible for them.