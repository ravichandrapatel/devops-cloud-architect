# Quick Reference

> **Part of:** [terraform](../SKILL.md)
> **Purpose:** Commands only. Depth lives in the owner file — do not duplicate it here.

Works with `terraform` or `tofu` unless a row says otherwise.

## Load the owner, not this file

| Topic | Owner |
|-------|--------|
| Style, labels, `count`/`for_each`, `moved`, version floors | [code-patterns.md](code-patterns.md) |
| Module extract, aliases, examples/tests layout | [module-patterns.md](module-patterns.md) |
| `terraform test`, mocks, Terratest | [testing-frameworks.md](testing-frameworks.md) |
| Secrets, scanners, `.policy.hcl` | [security-compliance.md](security-compliance.md) |
| Backend, lock, recover, destroy | [state-management.md](state-management.md) |
| `terraform query`, `import` | [search-import.md](search-import.md) |
| `.tfcomponent.hcl` / Stacks | [stacks.md](stacks.md) |
| LSP rename vs `moved` | [code-intelligence-lsp.md](code-intelligence-lsp.md) |

## Commands

```bash
terraform fmt -recursive -check
terraform validate
tflint --init && tflint

terraform test
terraform test -filter=tests/defaults_unit_test.tftest.hcl
terraform test -verbose
terraform test -no-cleanup          # debug only

terraform plan -out tfplan
terraform show -json tfplan | jq -r '.'

terraform state list
terraform state show aws_instance.web
terraform state mv aws_instance.old aws_instance.web   # last resort; prefer moved {}
terraform state rm aws_instance.temporary              # unmanage; does not destroy
terraform state pull > backup-$(date +%Y%m%d).tfstate  # do not paste into chat
terraform state push backup.tfstate                    # dangerous; add -force if remote serial is higher
terraform force-unlock LOCK_ID                         # only after proving no run holds it
terraform force-unlock -force LOCK_ID                  # skips prompt

terraform init -migrate-state
terraform init -reconfigure
terraform init -backend-config="key=prod/terraform.tfstate"

terraform query                                        # 1.14+; see search-import.md
terraform query -generate-config-out=generated.tf      # new file only
terraform plan -generate-config-out=imported.tf        # 1.5+ import blocks; new file only

terraform stacks init && terraform stacks validate     # 1.13+; see stacks.md

terraform plan -refresh-only
terraform apply -refresh-only
```

Scanner: `checkov -d . --framework terraform` — rules in [security-compliance.md](security-compliance.md). Pipeline YAML: **gh-actions**.

**Back to:** [Main Skill File](../SKILL.md)
