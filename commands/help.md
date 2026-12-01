---
name: help
description: >-
  Router for this plugin's workflows: greenfield shaping vs fast
  execution, plus easy-to-confuse command pairs. One-shot; do not
  change files or set intensity.
---

# Command router

Display this card. One-shot: do **not** change mode, write files, or persist.

## Start here

| Situation | Path |
|-----------|------|
| No crisp plan yet (greenfield) | `/architect` → `/grill` → `/slice` → `/to-spec` → `/to-tickets` → `/implement` |
| Plan exists; ship the smallest diff | `/implement` (app) or `/gitops` (layout / Helm / Kustomize / Argo CD) or `/terraform` (HCL) |
| Live prod/shared env is degraded | `/triage` first; `/debug` only after it is stable |
| Local failing test / app repro | `/debug` |
| Intensity for this session | `/mode` `/lite` `/full` `/ultra` — card: `/mode-help` |

## Easy-to-confuse pairs

| Pair | Use |
|------|-----|
| `/grill` vs `/grilling` | Interview before shaping vs stress-test an existing plan |
| `/debug` vs `/triage` | Local/app repro vs stabilize live incident first |
| `/review` vs `/review-gha` | Diff quality vs Actions YAML rules |
| `/gh-audit` vs `/review-gha` | Audit/run logs vs workflow YAML |
| `/terraform` vs `/gitops` | `.tf` / query / Stacks vs Terragrunt / Helm / Kustomize / Argo CD |
| `/terraform` vs `/author-gha` | No CI templates in terraform; pipeline YAML is **gha** |
| `/python` vs `/tdd` | Coding standards vs red-green-refactor |
| `/sonar` vs `/mcp` | Quality gate / scanner jobs vs wiring connectors |
| `/research` vs `/sonar` | Docs MCP (**researcher**) vs quality gates (**sonar-triage**) |

## Also

| Command | Focus |
|---------|--------|
| `/domain` | `GLOSSARY.md` / ADRs |
| `/audit` `/debt` `/retro` | Whole-repo audit, `shortcut:` ledger, session friction |
| `/python` | Python coding standards (not `/tdd`) |
| `/author-gha` | Write Actions YAML until `validate.sh` is clean |
| `/research` | Cited primary-source note |
| `/mcp` | Add optional docs servers (k8s website / Red Hat). CRD catalog is already wired. |
