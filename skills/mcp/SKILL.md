---
name: mcp
description: >-
  Select and wire official read-only DevOps MCP servers. Mutations via GitOps
  or approval. Use for /mcp or when adding connectors to `.mcp.json`. Do not
  scaffold extra in-plugin MCP servers (sonarqube analysis MCP already ships).
permissions:
  - file_read
  - file_write
---

# MCP DevOps

Integration playbook:
[references/mcp.md](references/mcp.md).

This **plugin** registers MCP via root **`.mcp.json`**. Docs MCPs are
third-party remotes. The only in-plugin process is **`sonarqube`**
(`mcp-servers/sonarqube/`, GET-only analysis). Quality-gate work uses
**sonar** (`/sonar`), not this skill.

Apply **iac** read-only defaults, credential isolation, and
**mandatory risk closeout** on integration recommendations.

## Commands (root)

| Command | Focus |
|---------|--------|
| `/mcp` | Select and wire read-only MCP in `.mcp.json` |

## Validation

From this skill directory: `scripts/validate.sh` after edits.