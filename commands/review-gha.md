---
name: review-gha
description: Review GitHub Actions YAML against rules-catalog; remediate if asked. Prefer /author-gha to create.
---

# Review GHA

1. Load **gha** (`skills/gha/SKILL.md`).
2. Run `skills/gha/scripts/validate.sh` on named paths.
3. Report path, rule ID, severity, fix; remediate if asked.
4. Create new files with `/author-gha` instead.
5. Who-deleted / org audit-log / failed **run logs** → `/gh-audit`, not this command.
