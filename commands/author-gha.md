---
name: author-gha
description: Write or review GitHub Actions YAML via the github-actions skill and rules-catalog; validate with check_gha.py.
---

# Author / review GitHub Actions

1. Clarify: write, edit, or review-only.
2. Load the **`github-actions` skill**.
3. Apply **`skills/github-actions/rules-catalog.md`** only (no parallel checklist).
4. Validate with `python3 hooks/check_gha.py` and the catalog’s linters; fix until clean.
5. Review-only: table of path, rule ID, severity, fix — then remediate if asked.
