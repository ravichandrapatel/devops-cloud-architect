---
name: author-gha
description: Author or remediate GitHub Actions YAML via the gha skill; validate until exit 0.
---

# Author GHA

1. Load the **gha** skill (`skills/gha/SKILL.md`).
2. Apply `skills/gha/rules-catalog.md` as the single source of truth for rules.
3. Emit YAML from skill skeletons.
4. Run `skills/gha/scripts/validate.sh` on the files — fix until exit 0.
