---
name: review-gh-actions
description: Review GitHub Actions YAML against rules-catalog; remediate if asked. Prefer /author-gh-actions to create.
---

# Review GitHub Actions

1. Load **gh-actions** (`skills/gh-actions/SKILL.md`).
2. Run `skills/gh-actions/scripts/validate.sh` on named paths.
3. Report path, rule ID, severity, fix; remediate if asked.
4. Create new files with `/author-gh-actions` instead.
5. Who-deleted / org audit-log / failed **run logs** → `/gh-audit`, not this command.
