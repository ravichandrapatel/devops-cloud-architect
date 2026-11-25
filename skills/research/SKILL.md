---
name: research
description: Investigate a question against high-trust primary sources and capture the findings as a Markdown file in the repo. Use when the user wants a topic researched, docs or API facts gathered, or reading legwork delegated to a background agent.
permissions:
  - file_read
  - file_write
  - mcp
---

Checklist: [references/research.md](references/research.md).

Dispatch the **researcher** subagent (`agents/researcher.md`) with a fresh context
window so you keep working while it reads.

Its job:

1. Investigate the question against **primary sources** (official docs, source code, specs, first-party APIs), not a secondary write-up of them. Follow every claim back to the source that owns it. Prefer the docs MCP servers in `.mcp.json`.
2. Write the findings to a single Markdown file, citing each claim's source.
3. Save it where the repo already keeps such notes; match the existing convention, and if there is none, put it somewhere sensible and say where.

## Commands (root)

| Command | Focus |
|---------|--------|
| `/research` | Background primary-source note |
