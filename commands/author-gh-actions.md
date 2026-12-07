---
name: author-gh-actions
description: Author or remediate GitHub Actions YAML via the gh-actions skill; validate until exit 0.
---

# Author GitHub Actions

1. Load the **gh-actions** skill (`skills/gh-actions/SKILL.md`).
2. Apply `skills/gh-actions/rules-catalog.md` as the single source of truth for rules.
3. Emit YAML from skill skeletons.
4. Run `skills/gh-actions/scripts/validate.sh` on the files — fix until exit 0.
