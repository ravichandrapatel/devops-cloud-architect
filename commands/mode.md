---
name: mode
description: >-
  Set infra intensity lite|full|ultra|off and apply blast-radius map, simplicity
  ladder, non-negotiable guardrails, and risk closeout. No arg: report level or
  enable default full.
---

# Intensity mode

1. Load **gitops** (`skills/gitops/SKILL.md`).
2. Argument: `lite` | `full` | `ultra` | `off` (default `full` if enabling).
   No argument: if intensity is off, enable **full**; else report the current level.
3. `off` / user says `stop` or `normal mode`: deactivate intensity for the session.
4. When active: pre-flight blast-radius map before IaC/cluster edits; walk the
   Infrastructure Simplicity Ladder; ship the smallest safe diff.
5. End with the mandatory risk closeout (skipped/unverified + primary risk).
6. For the command card: `/mode-help`. There is no token-budget flag.
