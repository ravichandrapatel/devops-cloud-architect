# Architecture Grilling, Vertical Slicing & IaC Simplicity

Use this reference with `/architect` and `/gitops` when designing cloud systems, refactoring infrastructure, or writing GitOps configurations.

Load **at most one** artifact reference when the change matches it: [helm.md](helm.md) (charts/values), [kustomize.md](kustomize.md) (overlays/patches), or [argocd.md](argocd.md) (Applications/ApplicationSets). Do not open all three. HCL modules, Stacks, tests, and state surgery: **terraform**.

## 1. Architecture Decision-Tree Interview (`/architect`, `/grill`)

Before generating architecture diagrams, Terraform/Terragrunt stacks, or Kubernetes manifests on open-ended requests, use **grilling** for frontier-round format (`❓ **Q1** ... ➡️`) and cover these upstream-to-downstream branches:

1. **Read repository conventions first:** Inspect existing `AGENTS.md`, repo steering docs, `GLOSSARY.md`, `docs/adr/`, directory layouts, and state backends—and dispatch **research** for provider/platform facts—so you never ask questions the codebase or docs already answer.
2. **Walk upstream-to-downstream:** Resolve foundational constraints before implementation details:
   - **Workload & SLO profile:** Traffic shape, stateful vs stateless, latency/availability targets, recovery objectives (RTO/RPO).
   - **Trust & tenancy boundaries:** Single vs multi-tenant, compliance scope, secret management, network isolation.
   - **Operational ownership:** Team size, CI/CD and GitOps tooling (Argo CD vs laptop apply), on-call maturity, FinOps budget ceiling.
3. **Challenge bloat (Ultra-mode check):** Push back if the design includes multi-region active-active, custom Kubernetes operators, service meshes, or multi-cloud abstractions without concrete SLO or regulatory requirements.
4. **Record settled decisions:** Load **domain** to write or update a concise ADR (`docs/adr/NNNN-title.md`) when hard-to-reverse trade-offs settle.

## 2. Vertical Tracer-Bullet Infrastructure Slicing (`/slice`)

Slice platform delivery vertically so each increment can be applied, verified, and observed end-to-end:

- **Slice 1 (Walking Skeleton):** Minimal network boundary + least-privilege OIDC/IAM role + smallest runtime target + health endpoint + basic log/metric emission.
- **Slice 2+ (Iterative Capabilities):** Add stateful persistence, ingress/edge routing, autoscaling, policy enforcement, and failure alerts one vertical slice at a time.
- **Dependency declaration:** Explicitly mark blocking edges (`Slice 2 blocked by Slice 1 state outputs`) and name the exact verification seam (`terraform plan`, `helm template` / `kustomize build`, `kyverno apply`, `curl /healthz`) for each slice.

## 3. Infrastructure Simplicity Ladder (IaC & GitOps)

Choose the first rung that completely satisfies the requirement:

1. **Skip it:** Do not provision speculative environments, unused feature flags, or "future-proofing" variables. Note omitted items in one line.
2. **Reuse in-repo:** Use existing repo modules, Terragrunt units, Helm library charts, or Kustomize bases.
3. **Managed cloud/platform primitive:** Prefer serverless or managed services (IAM, EventBridge, Step Functions, Cloud Run, ECS Fargate, managed Postgres) over self-hosted cluster add-ons when operationally sufficient.
4. **Vetted provider/upstream module:** Use official provider resources or established upstream modules/charts rather than custom scripts.
5. **Shallow, explicit HCL/YAML:** Keep module and values inputs minimal. Prefer Kustomize overlays or Helm values over a new wrapper chart. Avoid nested ternary chains and clever templating that obscures diffs.

GitOps (Argo CD) is the apply path for cluster YAML. Do not add a second controller or laptop `helm upgrade` / `kubectl apply -k` on the same objects.

## 4. Shift-Left Verification Seams (Red -> Green -> Refactor)

Before declaring IaC complete, verify at real boundaries:

1. **Static & Schema Validation:** `terraform fmt -check`, `terraform validate`, `tflint`, `helm lint`, `helm template` / `kustomize build` piped to `kubeconform`. For CRD fields, query MCP **flux-schema-catalog** (`get_schema`) instead of guessing. For Terragrunt flags, DAG, and upgrades, query MCP **terragrunt-docs**.
2. **Policy-as-Code Gate:** Run `kyverno apply`, `conftest test`, or `checkov` against rendered manifests/plans to enforce security and tagging invariants.
3. **Behavioral / Integration Contract:** Run `terraform test` (`tftest.hcl`), Terratest, Helm unittest, or ephemeral preview environment smoke checks against real endpoints.
4. **Plan / Diff Inspection:** Terraform: no unexpected `-/+`. Helm/Kustomize: diff **rendered** YAML. Argo CD: `argocd app diff` is read-only — do not sync prod to inspect.

Pipeline YAML for those gates stays in **gha**.
