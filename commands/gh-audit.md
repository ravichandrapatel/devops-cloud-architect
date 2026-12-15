---
name: gh-audit
description: >-
  Read-only GitHub audit-log and lean Actions run-log investigation. Not
  workflow YAML review (/review-gh-actions).
---

# GitHub audit

1. Load **github-audit** (`skills/github-audit/SKILL.md`).
2. Follow `skills/github-audit/references/gh-query-examples.md`.
3. `gh auth status` only. If write/admin scopes are present, stop and ask the user for a read-only token. Do not `gh auth switch`.
4. Audit log with `--paginate --jq`. Actions: list → job JSON → `--log-failed`.
5. Durable notes go in the **consumer** repo using `skills/github-audit/references/incidents/README.md` as a template.
6. End with mandatory closeout (unqueried window / truncation / 403).
