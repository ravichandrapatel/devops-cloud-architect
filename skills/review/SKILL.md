---
name: review
description: >-
  Diff review, whole-repo audit, shortcut-debt ledger, command router,
  intensity help, and session retro. Use for /help, /audit, /debt,
  /mode-help, /retro, or when reviewing a diff.
permissions:
  - file_read
  - file_write
---

# Review, audit, debt & retro

Quality and learning loops. Deep playbook:
[references/review.md](references/review.md).

For GitHub Actions YAML in scope, load **gha**. For `.py` diffs, also load **python**.

No token budget: less code → fewer tokens as a side effect.

## Mandatory closeout

End every `/review`, audit summary, and retro with **1–2 lines**:

- **Skipped / unchecked** — what was not verified
- **Risk to watch** — primary operational or maintenance risk

## Commands (root)

| Command | Focus |
|---------|--------|
| `/help` | Workflow router (greenfield vs execute) + confuse-pairs |
| `/review` | Diff review (max 10): Must / Should / Nice + Verdict |
| `/audit` | Whole-repo/path audit (max 20), same format |
| `/debt` | Harvest `shortcut:` markers into a ledger |
| `/mode-help` | Intensity + command reference card |
| `/retro` | Friction → minimal `AGENTS.md` / CI / skill updates |

## Validation

From this skill directory: `scripts/validate.sh` after edits.