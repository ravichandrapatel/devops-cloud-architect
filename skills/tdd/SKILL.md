---
name: tdd
description: >-
  Vertical TDD (red-green-refactor), application Simplicity Ladder, and
  disciplined debugging. Use for /implement, /tdd, or when writing,
  refactoring, or debugging application code with minimal diffs.
permissions:
  - file_read
  - file_write
  - shell
---

# TDD & simplicity

Application implementation and debugging. Deep playbook:
[references/tdd.md](references/tdd.md).

## Aligned with iac

When the slice touches IaC, GitOps, or clusters, load **iac** for the Infrastructure Simplicity Ladder, blast-radius pre-flight, non-negotiable guardrails, and **mandatory risk closeout**. Application code uses this skill’s Simplicity Ladder; infra uses the ladder in **iac**.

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