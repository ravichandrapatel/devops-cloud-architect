---
name: sonar
description: >-
  Troubleshoot SonarQube / SonarCloud quality gates, scanner Compute Engine
  jobs, issues, hotspots, and measures via the read-only sonarqube MCP. Use
  for /sonar, failed quality gate, analysis not published, or scanner task
  FAILED. Not SonarQube infra (/api/system, clustering, deploy), not
  workflow YAML (/review-gha), and not live prod/cluster triage (/triage).
permissions:
  - file_read
  - mcp
---

# SonarQube analysis troubleshooting

Load [references/sonar.md](references/sonar.md) only. Do not open a second reference.

Use MCP server **`sonarqube`** only (`quality_gate_status`, `search_issues`,
`search_hotspots`, `component_measures`, `scanner_jobs`, `find_project`,
`list_branches`, `show_rule`). GET-only. Host is `SONAR_HOST_URL`.
On Copilot, run as the **sonar-triage** agent (`sonarqube/*` + read/search).
Do not dispatch **researcher** for quality gates.

## Boundaries

| Need | Command / skill |
|------|-----------------|
| Quality gate / issues / scan job | **this skill** (`/sonar`) |
| Workflow YAML that runs the scanner | `/review-gha` (**gha**) |
| GitHub Actions run logs | `/gh-audit` |
| Production/cluster is down now | `/triage` first |
| Wire a different docs MCP | `/mcp` |

## Steps

1. **Do not print `SONAR_TOKEN`.** If tools fail with HTTP 401, ask the user to set `SONAR_HOST_URL` and `SONAR_TOKEN` (and `SONAR_ORGANIZATION` on SonarCloud) in the host env. Do not read `.env` files.
2. Follow [references/sonar.md](references/sonar.md). Prefer `find_project` → `scanner_jobs` → `quality_gate_status` → leak-period issues.
3. Name branch vs PR mismatch. A gate on `main` is not the PR gate.
4. **Do not write into this plugin.** Durable notes go in the **consumer** repo.

## Mandatory risk closeout

End `/sonar` with **1–2 lines**: which project/branch was not queried, and the risk (stale CE task, wrong branch, truncated issue page).

## Commands (root)

| Command | Focus |
|---------|--------|
| `/sonar` | Read-only quality gate and scanner troubleshooting |

## Validation

From this skill directory: `scripts/validate.sh` after edits.
