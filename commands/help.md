---
name: help
description: >-
  Router for this plugin's workflows, plus easy-to-confuse command
  pairs. One-shot; do not change files or set intensity.
---

# Command router

Display this card. One-shot: do **not** change mode, write files, or persist.

## Start here

| Situation | Path |
|-----------|------|
| No crisp plan yet | `/architect` |
| Ship the smallest diff | `/implement` (app) or `/gitops` (layout / Helm / Kustomize / Argo CD) or `/terraform` (HCL) |
| Local failing test / app repro | `/app-debug` |
| Intensity for this session | `/mode` `/lite` `/full` `/ultra` — card: `/mode-help` |

## Easy-to-confuse pairs

| Pair | Use |
|------|-----|
| `/review` vs `/review-gh-actions` | Diff quality vs Actions YAML rules |
| `/gh-audit` vs `/review-gh-actions` | Audit/run logs vs workflow YAML |
| `/terraform` vs `/gitops` | `.tf` / query / Stacks vs Terragrunt / Helm / Kustomize / Argo CD |
| `/terraform` vs `/author-gh-actions` | No CI templates in terraform; pipeline YAML is **gh-actions** |
| `/research` vs `/sonar` | Docs MCP (**researcher**) vs quality gates (**sonar-triage**) |

## Also

| Command | Focus |
|---------|--------|
| `/domain` | `GLOSSARY.md` / ADRs |
| `/audit` `/debt` `/retro` | Whole-repo audit, `shortcut:` ledger, session friction |
| `/python` | Python coding standards |
| `/author-gh-actions` | Write Actions YAML until `validate.sh` is clean |
| `/research` | Cited primary-source note |
