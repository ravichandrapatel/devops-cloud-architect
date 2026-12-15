---
name: gitops-platform
description: >-
  Multi-stack layout, Helm, Kustomize, and Argo CD: state boundaries,
  promotion, and shift-left gates. Use for /gitops. Not intensity levels or
  the simplicity ladder (/mode). Not product shaping (/architect). Not
  Terraform modules, Stacks (.tfcomponent.hcl / .tfdeploy.hcl), tests, or
  state (/terraform). Not workflow YAML (/gh-actions).
permissions:
  - file_read
  - file_write
  - shell
---

# GitOps

Platform layout and GitOps. Load **one** row from the table. Do not open a
second reference unless the edit crosses that boundary (a chart and its
Application, an overlay and its Application). Load **terraform-hcl** for `.tf`
modules, Stacks (`.tfcomponent.hcl` / `.tfdeploy.hcl`), tests, and state.
Load **gh-actions** for workflow YAML. Product shaping stays on **decision-architect**.

The blast-radius scope, simplicity ladder, never-cut guardrails, levels, and
risk closeout live on **intensity** (`skills/intensity/SKILL.md`). The
session hook injects it; on a host without hooks, read it before editing.

## Diagnose (load on demand)

| Need | Load |
|------|------|
| Layout, promotion, slicing, verification seams | [gitops.md](references/gitops.md) |
| Helm chart, values, `helm lint` / `helm template` | [helm.md](references/helm.md) |
| Kustomize overlay, patches, `kustomize build` | [kustomize.md](references/kustomize.md) |
| Argo CD Application / ApplicationSet / patterns (App of Apps, matrix, previews) | [argocd.md](references/argocd.md) |
| Kubernetes / Flux / Argo / ecosystem CRD fields | MCP **flux-schema-catalog** (`get_schema`) |
| Terragrunt HCL, flags, DAG, upgrades | MCP **terragrunt-docs** (`search_docs` / `lookup_reference` / `modernize`) |
| Terraform Stacks (`.tfcomponent.hcl` / `.tfdeploy.hcl`) | **terraform-hcl** |
| `.tf` modules, tests, query/import, state surgery | **terraform-hcl** |
| Workflow YAML | **gh-actions** |

## Commands (root)

| Command | Focus |
|---------|--------|
| `/gitops` | Layout or GitOps with shift-left gates |

## Validation

From this skill directory: `scripts/validate.sh` after edits.
