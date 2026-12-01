---
name: gh-audit
description: >-
  Investigate GitHub audit logs and Actions run logs with read-only gh CLI.
  Use for /gh-audit, who deleted a repo/branch/secret, org or enterprise
  audit-log queries, or lean failed-job log pulls. Not for workflow YAML
  review (/review-gha) or live prod/cluster triage (/triage).
permissions:
  - file_read
  - file_write
  - shell
---

# GitHub audit

Read-only `gh` forensics. Load **one** reference.
[references/gh-query-examples.md](references/gh-query-examples.md) for a lookup.
Load [references/incidents/README.md](references/incidents/README.md) only when
the user wants a durable note in **their** repo, never in this plugin.

## Boundaries

| Need | Command / skill |
|------|-----------------|
| Who changed GitHub org/repo/secret/branch | **this skill** (`/gh-audit`) |
| Failed Actions **run logs** | **this skill** (`gh run list` / `view --log-failed`) |
| Harden or lint workflow YAML | `/review-gha` (**gha**) |
| Production/cluster is down now | `/triage` first |

## Steps

1. **Auth is read-only policy, not a switch.** Confirm `gh` is installed. Run `gh auth status`. Use only `GET` / `gh run list` / `gh run view`. If scopes include write/admin/delete, **stop** and tell the user to rerun with a read-only token. Do **not** `gh auth switch`, do not set or print `GH_TOKEN`.

2. **Audit log.** Org: `GET /orgs/{org}/audit-log`. Enterprise: `GET /enterprises/{enterprise}/audit-log`. Always `--paginate` with `--jq` (not a piped `jq '.[]'`, which drops later pages). Filter with concrete `action:` values and `created:` windows from [gh-query-examples.md](references/gh-query-examples.md).

3. **Actions logs, cheapest first.** `gh run list --limit` → `gh run view --json jobs` → `gh run view --log-failed`. Do not download full logs for every run.

4. **Do not write into this plugin.** If the user wants a durable note, copy the template into **their** repo (`docs/incidents/` or that repo’s existing notes path). Never append customer org, actor, or secret names to `skills/gh-audit/`.

5. **Report.** Chronological events. Separate **facts** from hypotheses. Name pagination, retention, and 403/SSO limits.

## Mandatory risk closeout

End `/gh-audit` with **1–2 lines**: what was not queried (window, pages, missing audit-log permission), and the risk (silent truncation, missed deletion).

## Commands (root)

| Command | Focus |
|---------|--------|
| `/gh-audit` | Read-only audit-log + lean Actions log investigation |

## Validation

From this skill directory: `scripts/validate.sh` after edits.
