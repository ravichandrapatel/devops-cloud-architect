# AGENTS.md

Guidance for coding agents working **on this plugin repo**. This file is not a plugin component and is not a Cursor/Claude subagent. Subagents live in `agents/` (for example `agents/researcher.md`).

## Package model

One source tree, installed straight from git. There is no build step and nothing generated.

| Host | Manifest | Hooks |
|------|----------|-------|
| Claude Code, GitHub Copilot (CLI and VS Code) | `.claude-plugin/plugin.json` | `hooks/hooks.json` |
| Cursor | `.cursor-plugin/plugin.json` | `hooks/cursor-hooks.json` |
| Codex | `.codex-plugin/plugin.json` | `hooks/hooks.json` |

All three manifests point at the same `skills/`, `commands/`, `agents/`, and `.mcp.json`. `.claude-plugin/marketplace.json` lists the plugin for Claude Code, Copilot, and Codex installs.

## Commands

```bash
./scripts/validate.sh                  # manifests, versions, skills, commands, agents, hooks, MCP
python3 scripts/bump_version.py 0.2.0  # set the version in every manifest
python3 scripts/bump_version.py --check
```

Bump the version (semver) in every release that changes plugin files. Claude Code ships an update only when the version changes. Keep `version` out of the marketplace entry.

Do not commit `dist/`, `.venv/`, `.env`, or tokens.

## Boundaries

- SonarQube MCP is GET-only (`mcp-servers/sonarqube`). Do not add write APIs or `/api/system`.
- Copilot **researcher** is docs-only; quality gates use **sonar-triage** (`sonarqube/*`).
- Terraform skill omits upstream CI/CD templates; pipeline YAML stays in **gh-actions**.
- Hooks are `python3` scripts in `hooks/scripts/` (`post_tool_hook.py` for GHA YAML + `terraform fmt -check`; `intensity.py` + `repo_map.py` for the always-on ruleset). Do not switch them to bash-only commands. Hooks must exit 0 and never wait on stdin past one second.
- `hooks/cursor-hooks.json` is Cursor format. `hooks/hooks.json` is Claude format and serves Claude Code, Copilot, and Codex. Every hook command ends with its host (`cursor` / `claude`), which picks the documented output shape. The one runtime check: `claude` becomes `copilot` when `COPILOT_PLUGIN_ROOT` is set, because Copilot reads only top-level `additionalContext`. Do not add other environment sniffing.
- Agents need a `tools:` list of Claude Code names (`Read`, `Grep`, `Glob`, …) plus `mcp__plugin_devops-cloud-architect_<server>__*` and `<server>/*` for MCP. Claude Code and Copilot ignore `readonly`; Claude Code refuses to start an agent whose `tools:` entries all fail to resolve.
- `skills/intensity/SKILL.md` is injected verbatim by the session hook. Keep it short, keep one `| **level** |` table row per level (the hook filters on them), and run `hooks/scripts/intensity.py --self-check` after edits.
- Do not read or print secrets.
- Do not push unless the user explicitly approves the push.
