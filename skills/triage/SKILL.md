---
name: triage
description: >-
  Production incident triage: stabilize first, five-layer fault isolation,
  fix in source of truth, anti-regression guardrails. Use for /triage when
  production, CI/CD, or cluster health is degraded. After mitigation, hand
  application bugs to the tdd skill.
permissions:
  - file_read
  - file_write
  - shell
---

# Incident & troubleshooting

Outage and degradation response. Deep playbook:
[references/triage.md](references/triage.md).

After mitigation, hand app regressions to `/debug` (**tdd**).
For IaC fixes, load **iac** (blast-radius, guardrails).

## Mandatory risk closeout

End triage and fix recommendations with **1–2 lines**:

1. What was skipped or not verified (E2E, load, other cells/regions)
2. The primary operational risk to watch

## Commands (root)

| Command | Focus |
|---------|--------|
| `/triage` | Stabilize, isolate, fix in SoT, add guardrails |

## Validation

From this skill directory: `scripts/validate.sh` after edits.