---
name: diff-review
description: >-
  Diff review, repo audit, shortcut-debt ledger, command router, and session
  retro. Use for /review, /audit, /help, /debt, /mode-help, and /retro.
  Not workflow YAML (/gh-actions) and not GitHub audit logs (/gh-audit).
permissions:
  - file_read
  - file_write
---

# Review, audit, debt & retro

Quality and learning loops. Load **one** section of
[references/review.md](references/review.md) for the command in use. Do not
read the other sections.

Workflow YAML stays on **gh-actions**. Load **python-standards** only when the diff is `.py`.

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