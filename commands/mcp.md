---
name: mcp
description: Select and wire official read-only DevOps MCP servers in .mcp.json.
---

# MCP

1. Load **mcp** (`skills/mcp/SKILL.md`).
2. Follow `skills/mcp/references/mcp.md`.
3. Root `mcp.json` / `.mcp.json` is always-on (terraform, cloud docs, **flux-schema-catalog** for CRDs, **terragrunt-docs**, sonarqube). Add Kubernetes GitMCP or Red Hat with `/mcp` only when needed. The only in-plugin MCP is `sonarqube` (GET-only). Do **not** add another.
4. Other custom FastMCP belongs in a **consumer** repo. Keep production mutations behind GitOps or explicit human approval. Quality gates: `/sonar`.
5. Apply **gitops** mandatory risk closeout on integration recommendations.