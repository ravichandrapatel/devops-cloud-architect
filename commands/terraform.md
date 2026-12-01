---
name: terraform
description: >-
  Terraform / OpenTofu modules, tests, query/import, Stacks, and scans.
  Not CI YAML (/author-gha). Terragrunt live layout is /gitops.
---

# Terraform

1. Load **terraform** (`skills/terraform/SKILL.md`).
2. Follow the diagnose table; load only the matching `skills/terraform/references/` file.
3. Use MCP **terraform** for registry docs. Terragrunt docs: MCP **terragrunt-docs** via `/gitops`. Do not emit GitHub Actions / GitLab workflow YAML — that is `/author-gha`.
4. Architecture ladder and intensity stay on **gitops**. HashiCorp Stacks (`.tfcomponent.hcl`) stay on this skill.
5. Never destroy without `plan -destroy` and explicit confirmation.
6. End with mandatory closeout (unapplied plan / state risk).
