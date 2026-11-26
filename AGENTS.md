# AGENTS.md

Guidance for coding agents working **on this plugin repo**. This file is not an Agent Plugins 1.0 component and is not a Cursor/Claude subagent. Subagents live in `agents/` (for example `agents/researcher.md`).

## Package model

This directory is one Agent Plugins 1.0 source tree. Portable pieces are only:

- `plugin.json` (closed schema — no `skills`, `commands`, `hooks`, or `mcpServers` at the top level)
- `skills/<name>/SKILL.md`
- `mcp.json`

Commands, hooks, and subagents are host-specific. Edit the canonical files (`commands/`, `hooks/`, `agents/researcher.md`). Do not add or hand-edit `com.github.copilot/`; `scripts/package.sh` generates that namespace.

Host overlays (ignored by AP 1.0 clients): `.cursor-plugin/`, `.claude-plugin/`, `.codex-plugin/`, `.mcp.json`.

## Commands

```bash
./scripts/validate.sh
./scripts/package.sh --target ap        # spec-strict: plugin.json + skills/ + mcp.json + mcp-servers/
./scripts/package.sh --target copilot   # portable + generated com.github.copilot/
./scripts/package.sh --target cursor
./scripts/package.sh --check            # Copilot + AP layouts
```

Do not commit `dist/`, `.venv/`, or generated `com.github.copilot/`. Do not commit `.env` or tokens.

## Boundaries

- SonarQube MCP is GET-only (`mcp-servers/sonarqube`). Do not add write APIs or `/api/system`.
- Copilot **researcher** is docs-only; quality gates use **sonar-triage** (`sonarqube/*`).
- Terraform skill omits upstream CI/CD templates; pipeline YAML stays in **gha**.
- Post-tool hook is `python3 hooks/scripts/post_tool_hook.py` (GHA YAML + `terraform fmt -check`). Do not switch it back to a bash-only command.
- Do not read or print secrets.
- Do not push unless the user explicitly approves the push.
