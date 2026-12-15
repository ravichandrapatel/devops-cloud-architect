---
name: terraform-hcl
description: >-
  Write or refactor Terraform / OpenTofu .tf modules, HashiCorp HCL style,
  terraform test, moved/import/removed, terraform query (1.14+), Terraform
  Stacks (.tfcomponent.hcl), state lock/recovery, and provider upgrades. Use
  for /terraform. Not Terragrunt, Helm, Kustomize, or Argo CD (/gitops). Not
  CI workflow YAML (/author-gh-actions).
permissions:
  - file_read
  - file_write
  - shell
---

# Terraform & OpenTofu

Diagnose-first HCL aligned with [HashiCorp style](https://developer.hashicorp.com/terraform/language/style). Load **one** diagnose row. Do not open a second reference unless the change crosses that failure. Pipelines stay in **gh-actions**. Registry docs: MCP **`terraform`**. Terragrunt layout: **gitops-platform** + MCP **`terragrunt-docs`**.

## Boundaries

| Need | Skill |
|------|--------|
| `.tf` modules, tests, query/import, Stacks | **this skill** (`/terraform`) |
| Terragrunt live/catalog, blast-radius, cells | **gitops-platform** + MCP **terragrunt-docs** |
| Workflow YAML | **gh-actions** |
| Quality gate of scanned code | `/sonar` |

## Response contract

1. Runtime (`terraform`/`tofu`), version, providers, backend — state assumptions if unknown.
2. Risk: identity churn, secrets in state, lock/corruption, provider upgrade, testing gaps.
3. Remediation and tradeoffs.
4. Exact validation (`fmt -check`, `validate`, `plan -out`).
5. Rollback for destroy or state mutation.

Never apply production without a reviewed plan. Never `destroy` without `plan -destroy` and explicit confirmation. Never `-auto-approve` on destroy.

## Workflow

1. Capture runtime, providers, backend.
2. Diagnose; load one reference.
3. Propose HCL / `moved` / `import` / `removed` / query lists — not CI YAML.
4. Validate; emit the contract.

Each topic has **one** owner. Other files point; they do not restate.

## Diagnose (load on demand)

| Failure | Load |
|---------|------|
| Style, naming, file layout, `count`/`for_each`, `moved` | [code-patterns.md](references/code-patterns.md) |
| Secrets in state / tfvars / `.policy.hcl` | [security-compliance.md](references/security-compliance.md) |
| Lock, backend, recovery, destroy cascade | [state-management.md](references/state-management.md) |
| Module extract, variables/outputs, empty post-move plan | [module-patterns.md](references/module-patterns.md) |
| `terraform test` / Terratest / mocks | [testing-frameworks.md](references/testing-frameworks.md) |
| Unmanaged resources, `terraform query`, bulk import | [search-import.md](references/search-import.md) |
| `.tfcomponent.hcl` / `.tfdeploy.hcl` Stacks | [stacks.md](references/stacks.md) |
| Rename via LSP vs `moved` | [code-intelligence-lsp.md](references/code-intelligence-lsp.md) |
| Cheat sheet | [quick-reference.md](references/quick-reference.md) |
| Pipeline YAML / plan artifact in CI | **gh-actions** |

## Closeout

**1–2 lines:** what was not applied, and the state or destroy risk.

## Commands

| Command | Focus |
|---------|--------|
| `/terraform` | Modules, tests, query/import, Stacks (not CI YAML) |

## Validation

From this skill directory: `scripts/validate.sh` after edits.
