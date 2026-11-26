---
name: mcp
description: Select and wire official read-only DevOps MCP servers in .mcp.json.
---

# MCP

1. Load **mcp** (`skills/mcp/SKILL.md`).
2. Follow `skills/mcp/references/mcp.md`.
3. Wire third-party connectors via plugin root `.mcp.json`. The only in-plugin MCP is `sonarqube` (GET-only). Do **not** add another.
4. Other custom FastMCP belongs in a **consumer** repo. Keep production mutations behind GitOps or explicit human approval. Quality gates: `/sonar`.
5. Apply **iac** mandatory risk closeout on integration recommendations.