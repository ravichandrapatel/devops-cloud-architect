---
name: gitops
description: >-
  Change Terragrunt layout, Helm, Kustomize, or Argo CD with shift-left
  checks. Not Terraform modules or Stacks (/terraform).
---

# GitOps

1. Load **gitops-platform** (`skills/gitops-platform/SKILL.md`). Blast-radius scope, ladder, guardrails, and closeout come from **intensity** (`skills/intensity/SKILL.md`).
2. Load **one** reference. `skills/gitops-platform/references/gitops.md` for layout and promotion. Load `helm.md`, `kustomize.md`, or `argocd.md` only when the artifact is a chart, overlay, or Application — one of those, not all three. For Kubernetes/Flux/Argo CRD fields, use MCP **flux-schema-catalog** (`get_schema`). For Terragrunt, use MCP **terragrunt-docs**.
3. Terraform/OpenTofu modules, Stacks (`.tfcomponent.hcl` / `.tfdeploy.hcl`), tests, and state stay on **terraform-hcl**. Workflow YAML stays on `/author-gh-actions`.
4. Fail-closed: validate, lint, policy, and plan review before merge.
5. Fix root cause once in shared modules; grep all callers and environments.
6. End with the **intensity** risk closeout.
