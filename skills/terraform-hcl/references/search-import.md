# Search, query, and import

> **Part of:** [terraform](../SKILL.md)
> **Purpose:** Bring unmanaged resources under Terraform without CLI-only `terraform import`

Canonical docs: [list / query](https://developer.hashicorp.com/terraform/language/block/tfquery/list), [bulk import](https://developer.hashicorp.com/terraform/language/import/bulk), [import blocks](https://developer.hashicorp.com/terraform/language/import). Command list: [quick-reference.md](quick-reference.md).

Pipeline YAML for import jobs stays in **gh-actions**.

## Decision

| Runtime | Path |
|---------|------|
| Terraform **1.14+** and the provider exposes a **list** schema for the type | `.tfquery.hcl` + `terraform query` |
| Terraform **1.12+** identity import supported | `import { identity = { ... } }` |
| Terraform **1.5+** | declarative `import { to = ..., id = "..." }` |
| Older runtime | CLI `terraform import` (last resort) |

Do not start from CLI `terraform import` when a config-driven path exists.

## 1.14+ — `terraform query`

1. Confirm the provider lists the type:

```bash
terraform init
terraform providers schema -json | jq '
  .provider_schemas | to_entries[]
  | {provider: (.key | split("/")[-1]),
     list: (.value.list_resource_schemas // {} | keys)}
'
```

Empty `list` for that type → fall back to import blocks. The set of list resources grows by provider version; re-check, do not hardcode.

2. Write `discovery.tfquery.hcl` (not `.tf`):

```hcl
provider "aws" {
  region = "us-west-2"
}

list "aws_instance" "platform" {
  provider = aws

  config {
    filter {
      name   = "tag:Owner"
      values = ["platform"]
    }
    filter {
      name   = "instance-state-name"
      values = ["running"]
    }
  }

  limit = 50
}
```

`config` is provider-specific. Discover fields from `list_resource_schemas` in the schema JSON, not from memory.

3. Run:

```bash
terraform query
terraform query -generate-config-out=generated.tf
```

`-generate-config-out` must target a **new** file. Review before apply: drop computed attributes (`id`, `arn`, `*`), replace hardcodes with variables, rename `all_0` to a singular descriptive label.

4. Apply the generated `import` + `resource` blocks. Then:

```bash
terraform state list
terraform plan   # empty besides remaining cleanup of generated noise
```

Use `terraform show -json` for attribute values. Do **not** dump `terraform state pull` into chat or logs (plaintext secrets). Raw state is a last resort when `init` cannot run.

## Identity import (1.12+)

Query-generated blocks often use identity instead of a single `id`:

```hcl
import {
  to       = aws_instance.web
  provider = aws
  identity = {
    account_id = "123456789012"
    id         = "i-0abc123"
    region     = "us-west-2"
  }
}
```

Prefer this when the provider documents identity attributes. `id = "..."` remains valid for 1.5+ single-key types.

## Manual import (no list schema)

```hcl
resource "aws_db_instance" "existing" {
  identifier = "orders-prod"
  # required arguments only; strip computed after first plan
}

import {
  to = aws_db_instance.existing
  id = "orders-prod"
}
```

```bash
terraform plan
terraform apply   # imports; plan must not replace the live resource
```

Discover IDs with the cloud CLI / console, not invented training-data IDs.

## After import

- Plan shows **no replace** of the imported object.
- Commit `.tf` + `.terraform.lock.hcl`; never commit state or generated dumps that still contain secrets.
- If you extracted the resource into a module, emit `moved` in the same change (see [module-patterns.md](module-patterns.md)).

## LLM mistakes

- emits CLI `terraform import` in a script when `import` blocks or `terraform query` apply
- writes `.tfquery.hcl` `list` blocks for a type with no list schema
- leaves generated computed attributes in config so every plan diffs
- echoes `state pull` / `*.tfstate` into the transcript
- uses `terraform query` on OpenTofu or Terraform &lt; 1.14 without saying it will not work
