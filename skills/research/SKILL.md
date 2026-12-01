---
name: research
description: >-
  Investigate a question against primary sources and write a Markdown note
  in the repo. Use for /research or when docs or API facts need gathering.
  Not quality-gate troubleshooting (/sonar) and not live incidents
  (/triage).
permissions:
  - file_read
  - file_write
  - mcp
---

Load [references/research.md](references/research.md) only. Do not open a second reference.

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
