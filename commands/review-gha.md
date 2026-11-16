---
name: review-gha
description: Review GitHub Actions YAML against rules-catalog.md; optionally remediate. Prefer author-gha to create new files.
---

# Review GitHub Actions

1. Find workflow/composite YAML (or use paths the user named).
2. Apply **`skills/github-actions/rules-catalog.md`** via the `github-actions` skill.
3. Run `python3 hooks/check_gha.py` and catalog linters.
4. Output path, rule ID, severity, violation, fix; remediate if asked.

Create new workflows/actions with `/author-gha` instead.
