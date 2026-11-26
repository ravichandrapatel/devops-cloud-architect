---
name: iac
description: Change Terraform, Terragrunt, Helm, Kustomize, or Argo CD GitOps with shift-left checks.
---

# IaC

1. Load **iac** (`skills/iac/SKILL.md`) — blast-radius map, infra ladder, guardrails, closeout.
2. Follow `skills/iac/references/iac.md`. Load `skills/iac/references/helm.md`, `skills/iac/references/kustomize.md`, or `skills/iac/references/argocd.md` when the artifact is a chart, overlay, or Application. For Kubernetes/Flux/Argo CRD fields, use MCP **flux-schema-catalog** (`get_schema`). For Terragrunt, use MCP **terragrunt-docs**.
3. For Terraform/OpenTofu HCL (modules, tests, state), also load **terraform**. Workflow YAML stays on `/author-gha`.
4. Fail-closed: validate, lint, policy, and plan review before merge.
5. Fix root cause once in shared modules; grep all callers and environments.
6. End with mandatory risk closeout from this skill.