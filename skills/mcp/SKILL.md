---
name: mcp
description: >-
  Select and wire official read-only DevOps MCP servers. Mutations via GitOps
  or approval. Use for /mcp or when adding connectors to `.mcp.json`. Do not
  scaffold an in-plugin MCP server.
permissions:
  - file_read
  - file_write
---

# MCP DevOps

Integration playbook:
[references/mcp.md](references/mcp.md).

This **plugin** registers third-party MCP servers only via the root
**`.mcp.json`** (`mcpServers` entries). There is no in-plugin MCP server.

Apply **iac** read-only defaults, credential isolation, and
**mandatory risk closeout** on integration recommendations.

## Commands (root)

| Command | Focus |
|---------|--------|
| `/mcp` | Select and wire read-only MCP in `.mcp.json` |

## Validation

From this skill directory: `scripts/validate.sh` after edits.