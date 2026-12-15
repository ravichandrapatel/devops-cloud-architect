---
name: app-debug
description: >-
  Reproduce and fix an application bug in the working tree. Use for failing
  tests, local repros, stack traces, and code defects. Not IaC layout
  (/gitops) or workflow YAML (/review-gh-actions). Not Cursor Debug mode
  (/debug).
---

# App debug

Use for failing tests, local repros, and code defects in a working tree.

1. Reproduce, then minimize the failing case.
2. Hypothesize, instrument, and grep callers. Fix the defect once.
3. For `.py`, load **python-standards** (`skills/python-standards/SKILL.md`) and one matching reference.
4. Close with the **intensity** risk closeout when the fix ships.
