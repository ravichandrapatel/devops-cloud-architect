---
name: debt
description: >-
  Harvest shortcut deferral comments into a debt ledger.
---

# Shortcut debt

1. Load **diff-review** (`skills/diff-review/SKILL.md`).
2. Follow `skills/diff-review/references/review.md` § Shortcut debt.
3. Grep for `shortcut:` (and legacy `ponytail:`) comment markers; skip
   gitignored paths and non-deferral hits.
4. If the user names another marker word, grep that instead.
5. Report the ledger only. Write a file only if the user asks.
