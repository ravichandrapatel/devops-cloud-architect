# SonarQube / SonarCloud analysis playbook

Read-only MCP tools against the Web API. Not `/api/system`, not webhooks, not
issue assignment, not quality-gate create/update.

Env (host process, never committed): `SONAR_HOST_URL`, `SONAR_TOKEN`, optional
`SONAR_ORGANIZATION` (SonarCloud).

## Order

1. **`find_project`** — `key` if known, else `query`. Confirm the project key.
2. **`list_branches`** — if the failure is “wrong gate”, set `include_pull_requests: true`. Match the CI ref (branch name vs PR id).
3. **`scanner_jobs`** — current CE activity for that component.
   - `PENDING` / `IN_PROGRESS`: gate is stale; wait or inspect the running task.
   - `FAILED`: call again with `task_id` (stacktrace + warnings). Typical: token, `sonar.projectKey`, report path, Node/Java version, OOM.
   - No SUCCESS after the commit: analysis never published; QG tools will lie.
4. **`quality_gate_status`** — `project` + `branch` or `pull_request`. Read `projectStatus.status` and `conditions`. `ERROR` + which metric failed is the answer.
5. **`search_issues`** — same branch/PR. Default is **new code** + unresolved. Raise `page_size` only if paging (`paging.total`).
6. **`search_hotspots`** — only if a hotspot/security condition failed.
7. **`component_measures`** — `metric_keys` from the failed condition (`coverage`, `new_coverage`, `duplicated_lines_density`, `bugs`, …).
8. **`show_rule`** — when an issue `rule` key needs the message and profile activation.

## Common mismatches

- CI analyzed `feature/x` but you queried `main`.
- PR gate uses `pull_request=<id>`, not the branch name.
- SonarCloud missing `SONAR_ORGANIZATION` → empty search.
- Scanner succeeded locally, CE task `FAILED` on the server — trust `scanner_jobs`.

## Do not

- Call tools that are not on the server (there are no write tools).
- Dump full issue JSON when `paging.total` is huge; summarize counts + top rules.
- Put customer project keys or tokens into this plugin.
