---
name: terraform
description: >-
  Terraform / OpenTofu modules, tests, query/import, Stacks, and scans.
  Not CI YAML (/author-gh-actions). Terragrunt live layout is /gitops.
---

# Terraform

1. Load **terraform-hcl** (`skills/terraform-hcl/SKILL.md`).
2. Follow the diagnose table; load only the matching `skills/terraform-hcl/references/` file.
3. Use MCP **terraform** for registry docs. Terragrunt docs: MCP **terragrunt-docs** via `/gitops`. Do not emit GitHub Actions / GitLab workflow YAML — that is `/author-gh-actions`.
4. The ladder and levels stay on **intensity**; platform layout stays on **gitops-platform**. HashiCorp Stacks (`.tfcomponent.hcl`) stay on this skill.
5. Never destroy without `plan -destroy` and explicit confirmation.
6. End with mandatory closeout (unapplied plan / state risk).
