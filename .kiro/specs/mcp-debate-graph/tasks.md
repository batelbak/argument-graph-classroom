# Tasks: debate-graph MCP Server

Version 1.0 (beta, 2026-12-31). Task ID T-13 in `system-design.md` section 10.

- [x] 1. Configuration from the process environment, `APP_ENV=dev` only, missing variable named
  - _Requirements: REQ-MCP-3, REQ-MCP-4, REQ-MCP-12_
- [x] 2. API client per demo account: CSRF, login, re-login on 401, 5-second timeout, error codes
  - _Requirements: REQ-MCP-2, REQ-MCP-6, REQ-MCP-10, REQ-MCP-13, REQ-MCP-14_
- [x] 3. Tools `get_debate`, `add_argument`, `get_strength`, `find_unattacked`; input validation; text as data
  - _Requirements: REQ-MCP-1, REQ-MCP-5, REQ-MCP-7, REQ-MCP-8, REQ-MCP-9_
- [x] 4. Call log without secrets or argument text
  - _Requirements: REQ-MCP-11_
- [ ] 5. Create `.kiro/settings/mcp.json` (snippet in the README) after team approval, set the six account variables in the user environment, and record a live demonstration in Kiro
- [ ] 6. Move from `mcp` 1.x (`FastMCP`) to 2.x (`MCPServer`), or keep the pin and record the decision