---
name: mcp
description: Select and wire official read-only DevOps MCP servers in .mcp.json.
---

# MCP

1. Load **mcp** (`skills/mcp/SKILL.md`).
2. Follow `skills/mcp/references/mcp.md`.
3. Wire third-party connectors via plugin root `.mcp.json` only. Do **not** add an in-plugin MCP server.
4. Custom FastMCP belongs in a **consumer** repo, never this plugin. Keep production mutations behind GitOps or explicit human approval.
5. Apply **iac** mandatory risk closeout on integration recommendations.