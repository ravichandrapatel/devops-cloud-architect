---
name: mcp
description: >-
  Select and wire official read-only DevOps MCP servers. Mutations via GitOps
  or approval. Use for /mcp or when adding connectors to `.mcp.json`. Not
  quality-gate troubleshooting (/sonar) and not extra in-plugin MCP servers.
permissions:
  - file_read
  - file_write
---

# MCP DevOps

Load [references/mcp.md](references/mcp.md) only. Do not open a second reference.

This **plugin** registers MCP via root **`.mcp.json`**. Docs MCPs are
third-party remotes. The only in-plugin process is **`sonarqube`**
(`mcp-servers/sonarqube/`, GET-only analysis). Quality-gate work uses
**sonar** (`/sonar`), not this skill.

Apply **gitops** read-only defaults, credential isolation, and
**mandatory risk closeout** on integration recommendations.

## Commands (root)

| Command | Focus |
|---------|--------|
| `/mcp` | Select and wire read-only MCP in `.mcp.json` |

## Validation

From this skill directory: `scripts/validate.sh` after edits.