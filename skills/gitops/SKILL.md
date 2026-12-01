---
name: gitops
description: >-
  Multi-stack layout, Helm, Kustomize, and Argo CD: blast-radius, promotion,
  and intensity (lite|full|ultra). Use for /gitops and /mode. Platform half
  of /architect. Not product shaping (/shape). Not Terraform modules, Stacks
  (.tfcomponent.hcl / .tfdeploy.hcl), tests, or state (/terraform). Not
  workflow YAML (/gha).
permissions:
  - file_read
  - file_write
  - shell
---

# GitOps

Platform layout and GitOps. Load **one** row from the table. Do not open a
second reference unless the edit crosses that boundary (a chart and its
Application, an overlay and its Application). Load **terraform** for `.tf`
modules, Stacks (`.tfcomponent.hcl` / `.tfdeploy.hcl`), tests, and state.
Load **gha** for workflow YAML. Product shaping stays on **shape**.

## Diagnose (load on demand)

| Need | Load |
|------|------|
| Layout, blast-radius, promotion, ladder | [gitops.md](references/gitops.md) |
| Helm chart, values, `helm lint` / `helm template` | [helm.md](references/helm.md) |
| Kustomize overlay, patches, `kustomize build` | [kustomize.md](references/kustomize.md) |
| Argo CD Application / ApplicationSet / patterns (App of Apps, matrix, previews) | [argocd.md](references/argocd.md) |
| Kubernetes / Flux / Argo / ecosystem CRD fields | MCP **flux-schema-catalog** (`get_schema`) |
| Terragrunt HCL, flags, DAG, upgrades | MCP **terragrunt-docs** (`search_docs` / `lookup_reference` / `modernize`) |
| Terraform Stacks (`.tfcomponent.hcl` / `.tfdeploy.hcl`) | **terraform** |
| `.tf` modules, tests, query/import, state surgery | **terraform** |
| Workflow YAML | **gha** |

## Intensity modes

Default **full**. Active for the session until the user says `stop` /
`normal mode`, `/mode off`, or picks another level.

| Level | Behavior |
|-------|----------|
| **lite** | Build what was asked. Name the smaller option in one line and let the user pick. |
| **full** | Default. Apply the ladder; ship the smallest safe diff. |
| **ultra** | Also question the request before building: push back on premature multi-region, service meshes, custom operators, or wrapper modules not justified by real SLOs/compliance. |
| **off** | Intensity rules inactive for the session. |

Switch: `/mode lite|full|ultra|off`, `/lite`, `/full`, or `/ultra`. Card: `/mode-help`.

Tokens and cost are not budgets — they fall when the change is smaller. Do not
golf for token count; never cut guardrails below.

## Pre-flight blast-radius map

Before editing IaC or clusters:

1. Name target modules / charts / workflows and **state boundaries**
2. List downstream **outputs and callers** (grep once; fix the root cause once)
3. Flag destructive ops (`replace` / `destroy` / force-new)
4. Note CI `plan` / policy gates that must stay green

## Infrastructure Simplicity Ladder

Walk rungs in order; stop at the first that fully solves the task:

1. **Skip it** — omit unrequested regions, toggles, options
2. **Reuse in-repo** — existing module, chart, workflow, pattern
3. **Managed cloud/platform primitive** — AWS/GCP/Azure/Kubernetes built-in
4. **Official vetted module/operator** — pinned, reviewed upstream
5. **Flat explicit config** — last resort before a new wrapper layer

No thin pass-through Terraform/Terragrunt wrappers that only rename variables.
A module must encode real defaults or multi-resource invariants.

## Non-negotiable infra guardrails

Never cut:

- Least-privilege IAM / RBAC
- Short-lived OIDC credentials (no long-lived cloud keys in CI)
- Encryption in transit and at rest where the platform expects it
- Private data-store boundaries
- State locking, backups, and `prevent_destroy` where required
- Automated CI `plan` (and policy) gates before apply

Also never cut: validation at trust boundaries, error handling that prevents
data loss, anything the user explicitly asked for.

## Smallest complete change

- Finish every part the task needs (callers, state, tests/policy checks broken by the change)
- No speculative features, “for later” options, or config nobody sets
- Bug/fix: grep every caller of the shared module or function; fix once upstream
- Between equal-size options, take the one correct on edge cases
- Non-trivial new logic leaves one fail-closed check (policy test, `terraform validate`, smoke probe, or assert)
- Known shortcuts get: `shortcut: <limit>, <when to upgrade>`

## Mandatory risk closeout

End every architecture / IaC / troubleshoot / MCP response with **1–2 lines**:

1. What was skipped or not verified
2. The primary operational risk to watch

## Commands (root)

| Command | Focus |
|---------|--------|
| `/gitops` | Layout or GitOps with shift-left gates |
| `/architect` | Architecture decision-tree (also load **shape**) |
| `/mode`, `/lite`, `/full`, `/ultra` | Set intensity and apply this skill |
| `/mode-help` | Intensity + related command card (review) |

## Validation

From this skill directory: `scripts/validate.sh` after edits.