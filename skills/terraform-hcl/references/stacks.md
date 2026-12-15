# Terraform Stacks

> **Part of:** [terraform](../SKILL.md)
> **Purpose:** `.tfcomponent.hcl` / `.tfdeploy.hcl` — HashiCorp Stacks, not Terragrunt

Canonical docs: [Terraform Stacks](https://developer.hashicorp.com/terraform/language/stacks). CLI: Terraform **1.13+**. Stacks run on HCP Terraform.

This is a **different language** from root-module HCL. Terragrunt live/catalog layout stays on **gitops-platform** + MCP **`terragrunt-docs`**. Do not mix Stacks files into a Terragrunt unit, and do not emit Stacks when the user asked for Terragrunt.

Pipeline YAML stays in **gh-actions**. Do not add CI templates here.

## When to load this file

- Files named `*.tfcomponent.hcl` or `*.tfdeploy.hcl`
- `terraform stacks …` commands
- Multi-deployment orchestration **inside HashiCorp Stacks** (not cells / Terragrunt)

## Files (repo root of the Stack)

| File | Role |
|------|------|
| `.terraform-version` | Exact Terraform version (example: `1.14.5`) |
| `*.tfcomponent.hcl` | Variables, providers, components, outputs |
| `*.tfdeploy.hcl` | Deployments, identity tokens, stores |
| `.terraform.lock.hcl` | Commit it |
| `modules/` | Optional local component sources |

```
my-stack/
├── .terraform-version
├── variables.tfcomponent.hcl
├── providers.tfcomponent.hcl
├── components.tfcomponent.hcl
├── outputs.tfcomponent.hcl
├── deployments.tfdeploy.hcl
└── .terraform.lock.hcl
```

## Differences from ordinary HCL

- Component `source` is a module (local, registry, or git). Modules used as components **must not** declare `provider` blocks — providers live in the Stack.
- Provider aliases are in the block header: `provider "aws" "this" { config { ... } }`.
- Providers and components may use `for_each`.
- Stack variables require `type`; they do **not** support `validation`.
- Stack outputs require `type`; no `precondition`.
- Credentials: `ephemeral = true` on identity tokens; prefer OIDC (`identity_token` + `assume_role_with_web_identity`), not static keys.
- Destroy a deployment by setting `destroy = true`, uploading, approving the destroy run, then removing the block. UI destroy is not the path.

## CLI (no `plan` / `apply`)

```bash
terraform stacks init
terraform stacks validate
terraform stacks fmt
terraform stacks configuration upload   # triggers deployment runs
```

Watch/approve with `terraform stacks deployment-run …` / `deployment-group …`. CLI watch streams; automation should use the HCP API instead of a hanging watch.

## Default workflow

1. Confirm Terraform ≥ 1.13 and HCP Stacks is actually the target (not Terragrunt).
2. One component per shared lifecycle; pass `inputs` and `providers` explicitly.
3. At least one `deployment` (max 20). Isolate env/region/account as separate deployments.
4. `terraform stacks validate` locally. Upload only after review.
5. Closeout: what was **not** uploaded, and which deployment would destroy if `destroy = true`.

## Out of scope here

- Sentinel / Terraform Policy (`.policy.hcl`) — see [security-compliance.md](security-compliance.md)
- Provider Go SDK — not this plugin
- Packer — not this plugin
