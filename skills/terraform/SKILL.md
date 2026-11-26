---
name: terraform
description: >-
  Write or refactor Terraform / OpenTofu .tf modules, HCL style, terraform
  test, moved/import/removed blocks, state lock and corruption recovery, and
  provider upgrades. Use for /terraform. Not multi-stack layout, blast-radius,
  or environment promotion (/iac). Not CI workflow YAML (/author-gha).
permissions:
  - file_read
  - file_write
  - shell
---

# Terraform & OpenTofu

Diagnose-first HCL. Load only the matching reference. Pipelines stay in **gha**. Registry docs: MCP **`terraform`**. Terragrunt layout: **iac** + MCP **`terragrunt-docs`**.

## Boundaries

| Need | Skill |
|------|--------|
| `.tf` modules, tests, state surgery | **this skill** (`/terraform`) |
| Multi-stack layout, blast-radius, Terragrunt/cells | **iac** + MCP **terragrunt-docs** |
| Workflow YAML | **gha** |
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
3. Propose HCL / `moved` / `import` / `removed` — not CI YAML.
4. Validate; emit the contract.

## Diagnose (load on demand)

| Failure | Load |
|---------|------|
| Address churn, `count`/`for_each`, `moved` | [code-patterns.md](references/code-patterns.md) |
| Secrets in state / tfvars | [security-compliance.md](references/security-compliance.md) |
| Lock, backend, recovery, destroy cascade | [state-management.md](references/state-management.md) |
| Module layout, variables/outputs | [module-patterns.md](references/module-patterns.md) |
| `terraform test` / Terratest / mocks | [testing-frameworks.md](references/testing-frameworks.md) |
| Rename via LSP vs `moved` | [code-intelligence-lsp.md](references/code-intelligence-lsp.md) |
| Cheat sheet | [quick-reference.md](references/quick-reference.md) |
| Pipeline YAML / plan artifact in CI | **gha** |

## Closeout

**1–2 lines:** what was not applied, and the state or destroy risk.

## Commands

| Command | Focus |
|---------|--------|
| `/terraform` | Modules, tests, state (not CI YAML) |

## Validation

From this skill directory: `scripts/validate.sh` after edits.
