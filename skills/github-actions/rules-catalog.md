# GitHub Actions rules catalog

**Single source of truth** for secure authoring. Agents, commands, `AGENTS.md`, and host rules must apply this file—do not copy or rewrite these requirements elsewhere.

IDs below are emitted by `hooks/check_gha.py`. Also run **actionlint** on every workflow, **Bandit** on Python used by Actions, and **ShellCheck** on shell scripts used by Actions.

## Permissions & runners (workflow)

| ID | Rule |
|----|------|
| `GHA_RULE_1` | Workflow declares top-level `permissions`; workflow-root write scopes forbidden (prefer `contents: read`) |
| `GHA_RULE_2` | Every job declares `permissions` |
| `GHA_RULE_3` | No `write-all` in any permissions block |
| `GHA_RULE_4` | Top-level permissions must not be `write-all` |
| `GHA_RULE_5` | `contents: write` jobs declare `environment` |
| `GHA_RULE_6` | Cloud OIDC actions require `id-token: write` |
| `GHA_RULE_7` | No bare `runs-on: self-hosted` (use labeled runners) |
| `GHA_RULE_8` | No `pull_request_target` trigger |

## Steps, shell & supply chain (workflow + composite)

| ID | Rule |
|----|------|
| `GHA_RULE_9` | Bash `run:` includes `set -euo pipefail` |
| `GHA_RULE_10` | No shell xtrace (`set -x` / `xtrace`) |
| `GHA_RULE_11` | Python uses `-u` or `PYTHONUNBUFFERED` |
| `GHA_RULE_12` | Actions pinned: 40-char SHA / `./` / `docker://` / internal `/actions/` tag |
| `GHA_RULE_13` | No `../` local action refs |
| `GHA_RULE_14` | Map `${{ inputs.* }}` via `env:`; never interpolate in `run:` |
| `GHA_RULE_15` | No static cloud credential env vars |
| `GHA_RULE_16` | No remote HTTP fetch piped into a shell |
| `GHA_RULE_17` | No `ACTIONS_ALLOW_UNSECURE_COMMANDS` |
| `GHA_RULE_18` | No known shell-injection expression patterns in `run:` |
| `GHA_RULE_19` | No HTTP client + secrets on the same `run:` line |
| `GHA_RULE_20` | No netcat-to-IP reverse-shell pattern |

## YAML dialect

| ID | Rule |
|----|------|
| `GHA_RULE_23` | No YAML merge keys (`<<:`); GitHub Actions does not support them — reuse with anchors (`&name` / `*name`) wherever the same block repeats |

## Meta

| ID | Rule |
|----|------|
| `GHA_RULE_21` | `GHA_SKIP_REASON` required when `GHA_SKIP_POLICY` is set |
| `GHA_RULE_22` | File must be valid YAML |

## Authoring defaults (not separate checker IDs)

| Practice | Requirement |
|----------|-------------|
| Timeouts | Set `timeout-minutes` on every job |
| Reuse shape | Prefer composite actions for single-job reuse; `workflow_call` for multi-job patterns |
| Naming | Job IDs `snake_case`; display names lowercase kebab-case |
| Anchors | Use `&` / `*` for repeated mappings/sequences; never `<<:` |
| actionlint | Run on all workflow YAML |
| Bandit | Run on Python scripts used by Actions |
| ShellCheck | Run on shell scripts used by Actions |
| Checker | After edits: `python3 hooks/check_gha.py <file.yml>` (or vendored `scripts/check_gha.py`) |

## Skips

Set both in the same `env` block:

```yaml
env:
  GHA_SKIP_POLICY: GHA_RULE_5
  GHA_SKIP_REASON: "documented exception"
```

`GHA_RULE_12` / `GHA_RULE_13` are paired — listing either suppresses both.
