---
name: debug
description: >-
  Reproduce and fix application/code bugs with a regression test. Not for live
  production incident stabilization (/triage).
---

# Debug (dev loop)

Use for failing tests, local repros, and code defects in a working tree.

1. Load **tdd** (`skills/tdd/SKILL.md`).
2. Follow `skills/tdd/references/tdd.md` (disciplined debugging loop).
3. If users are impacted in production **right now**, stop and run `/triage` first.
4. Reproduce → minimize → hypothesize → instrument → grep callers → fix once → regression test.
5. Close with **gitops** risk closeout when the fix ships.
