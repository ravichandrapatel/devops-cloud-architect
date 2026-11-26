---
name: iac
description: Change Terraform, Terragrunt, Helm, or GitOps with shift-left checks.
---

# IaC

1. Load **iac** (`skills/iac/SKILL.md`) — blast-radius map, infra ladder, guardrails, closeout.
2. Follow `skills/iac/references/iac.md` for shift-left verification and vertical infra slicing.
3. For Terraform/OpenTofu HCL (modules, tests, state), also load **terraform**. Workflow YAML stays on `/author-gha`.
4. Fail-closed: validate, lint, policy, and plan review before merge.
5. Fix root cause once in shared modules; grep all callers and environments.
6. End with mandatory risk closeout from this skill.