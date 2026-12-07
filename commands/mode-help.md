---
name: mode-help
description: Quick reference for intensity levels and related commands.
---

# Intensity help

Display this card. One-shot: do **not** change mode, write flags, or persist.

## Levels

| Level | Trigger | Behavior |
|-------|---------|----------|
| **Lite** | `/lite` or `/mode lite` | Build what was asked; name the smaller option in one line |
| **Full** | `/full` or `/mode` / `/mode full` | Smallest complete change + check where logic needs one + risk closeout. Default |
| **Ultra** | `/ultra` or `/mode ultra` | Also push back on unjustified scope before building |
| **Off** | `/mode off` or the whole message `normal mode` | Deactivate intensity rules for the session |

Level sticks until changed. Tokens/cost drop as a side effect of writing less —
there is **no token-budget setting** or host telemetry flag in this plugin.

## Hooks

| Event | What it does |
|-------|--------------|
| Session start (Claude Code and Codex also after compaction) | Injects the ruleset for the current level plus a repo map of existing modules, charts, overlays, Argo apps, reusable workflows, and code names |
| Prompt submit | Records `/mode`, `/lite`, `/full`, `/ultra`, `normal mode`; silent on every other prompt. Claude Code, Codex, and Copilot also get the new level's rules here |
| Subagent start (Claude Code, Codex, Copilot) | Passes the ruleset to subagents while a level is active |

Cursor (and Copilot builds older than CLI 1.0.65) take no context from the
prompt hook, so the level commands load the skill themselves there. Cursor cloud
agents skip session start and rely on the skill description.

## Related commands

| Command | What it does |
|---------|--------------|
| `/help` | Workflow router (greenfield vs execute) |
| `/mode`, `/lite`, `/full`, `/ultra` | Set intensity |
| `/review` | Diff review: bugs, security, load, tests, speed, lean |
| `/audit` | Same checks for the whole repo, ranked |
| `/debt` | Harvest `shortcut:` comments into a ledger |
| `/retro` | Session friction → minimal steering/CI updates |
| `/mode-help` | This card |

## Easy-to-confuse pairs

| Pair | Boundary |
|------|----------|
| `/gh-audit` vs `/review-gh-actions` | Audit/run logs vs workflow YAML lint |
| `/terraform` vs `/gitops` | HCL / query / Stacks vs Terragrunt / Helm / Argo CD layout |
| `/mode` vs `/gitops` | Ladder and levels for every change vs platform layout references |
| `/terraform` vs `/author-gh-actions` | No CI templates in terraform; pipeline YAML is gh-actions |

## Default level

Each new session starts at the default: env `DCA_INTENSITY`, else
`defaultMode` in `~/.config/devops-cloud-architect/config.json`
(`%APPDATA%\devops-cloud-architect\config.json` on Windows), else **full**.
Set it to `off` to start sessions inactive.

| Env | Effect |
|-----|--------|
| `DCA_INTENSITY` | Default level: `lite` / `full` / `ultra` / `off` |
| `DCA_REPO_MAP=0` | Skip the repo map at session start |
| `DCA_REPO_MAP_CHARS` | Repo map budget (default 2000 chars) |
| `DCA_INTENSITY_SUBAGENT_MATCHER` | Regex on the subagent type; only matches get the ruleset |
