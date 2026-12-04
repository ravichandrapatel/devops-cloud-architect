---
name: mode
description: >-
  Set intensity lite|full|ultra|off for the session: blast-radius scope,
  simplicity ladder, never-cut guardrails, and risk closeout. No arg: report
  the level, or enable the default.
---

# Intensity mode

1. Apply the requested level. If the context does not already show `INTENSITY CHANGED` followed by the rules, load **intensity** (`skills/intensity/SKILL.md`).
2. Argument: `lite` | `full` | `ultra` | `off`.
   No argument: if intensity is off, enable the default (`full` unless configured); else report the current level.
3. `off`, or the whole message `normal mode`: stop applying the intensity rules for the session.
4. The prompt hook records the level per project, so it survives compaction and reaches subagents. Hosts without hooks keep it for this conversation only.
5. For the command card: `/mode-help`. There is no token-budget flag.
