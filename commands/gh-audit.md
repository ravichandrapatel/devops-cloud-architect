---
name: gh-audit
description: >-
  Read-only GitHub audit-log and lean Actions run-log investigation. Not
  workflow YAML review (/review-gha) or live prod triage (/triage).
---

# GitHub audit

1. Load **gh-audit** (`skills/gh-audit/SKILL.md`).
2. Follow `skills/gh-audit/references/gh-query-examples.md`.
3. `gh auth status` only. If write/admin scopes are present, stop and ask the user for a read-only token. Do not `gh auth switch`.
4. Audit log with `--paginate --jq`. Actions: list → job JSON → `--log-failed`.
5. Durable notes go in the **consumer** repo using `skills/gh-audit/references/incidents/README.md` as a template.
6. End with mandatory closeout (unqueried window / truncation / 403).
