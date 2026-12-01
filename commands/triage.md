---
name: triage
description: >-
  Stabilize a live production incident, then isolate root cause. Not for local
  app debugging (/debug).
---

# Triage (incident)

Use when production (or a shared env) is degraded and blast radius must shrink first.

1. Load **triage** (`skills/triage/SKILL.md`).
2. Follow `skills/triage/references/triage.md` (stabilize first, then five-layer isolation).
3. Mitigate blast radius before deep forensics; preserve logs/evidence.
4. Fix in IaC/GitOps or app source of truth; load **gitops** for infra fixes.
5. After mitigation, hand app regressions to `/debug` + **tdd**; add CI/alert guards.
6. GitHub “who deleted X” or lean Actions **run logs** → `/gh-audit` after blast radius is contained.
