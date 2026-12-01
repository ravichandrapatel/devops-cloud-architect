---
name: tdd
description: >-
  Vertical TDD (red-green-refactor) and application debugging with minimal
  diffs. Use for /implement, /tdd, and /debug. Not infra layout or GitOps
  (/gitops), not live incidents (/triage), and not the Python style catalog
  (/python).
permissions:
  - file_read
  - file_write
  - shell
---

# TDD & simplicity

Application implementation and debugging. Load
[references/tdd.md](references/tdd.md) only. Do not open a second reference.

## Aligned with gitops

When the slice touches IaC, GitOps, or clusters, load **gitops** for the Infrastructure Simplicity Ladder, blast-radius pre-flight, non-negotiable guardrails, and **mandatory risk closeout**. Application code uses this skill’s Simplicity Ladder; infra uses the ladder in **gitops**.

For shaping before implementation, load **shape**; for CI YAML load **gha**. When the code is Python, also load **python** (coding standards).

## Mandatory risk closeout

End `/implement`, `/tdd`, and `/debug` with **1–2 lines**: skipped/unchecked, and the primary risk to watch.

## Commands (root)

| Command | Focus |
|---------|--------|
| `/implement` | Pre-flight + TDD + minimal diff |
| `/tdd` | One failing test at a real seam |
| `/debug` | Reproduce → minimize → fix once → regression test |

## Validation

From this skill directory: `scripts/validate.sh` after edits.