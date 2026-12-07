# Argo CD GitOps practices

Load with `/gitops` when the change is an Application, ApplicationSet, AppProject, sync policy, or GitOps promotion. Charts: [helm.md](helm.md). Overlays: [kustomize.md](kustomize.md). Do not `kubectl apply` / `helm upgrade` an app Argo CD still manages.

Git is the source of truth. The cluster is a projection. Live edits are drift.

Field names below match `argoproj.io/v1alpha1`. For the **full** schema, use [Exact schema](#exact-schema) — look up CRDs via Flux Schema MCP when wired; do not invent fields.

## Architecture

Official overview (diagram + component duties): [Architectural Overview](https://argo-cd.readthedocs.io/en/stable/operator-manual/architecture/). Component diagram and layers: [Component Architecture](https://argo-cd.readthedocs.io/en/stable/developer-guide/architecture/components/).

```text
                 UI / CLI / CI
                       |
                       v
                  API Server  (gRPC/REST, RBAC, webhooks, creds)
                       |
          +------------+------------+
          |                         |
          v                         v
     Repo Server              Application Controller
   (git/helm/oci cache,        (Application + AppProject
    render manifests)           reconcile live vs git)
          |                         |
          +----------+--------------+
                     |
                     v
                   Redis (cache)
                     |
                     v
              Destination Kube API
```

| Piece | Role |
|-------|------|
| **API Server** | App status, sync/rollback RPC, repo/cluster secrets, SSO/RBAC, Git webhooks |
| **Repo Server** | Fetch git/Helm/OCI at a revision; render Helm/Kustomize/plain YAML |
| **Application Controller** | Compare live vs desired; OutOfSync; optional self-heal; hooks |
| **ApplicationSet Controller** | Reconcile ApplicationSet → Application objects |
| **Redis** | Cache kube + git; some UI ops |
| **Git / Helm / OCI** | Desired state (not the live cluster) |

Install manifests (what actually lands in the `argocd` namespace): [argoproj/argo-cd `manifests/`](https://github.com/argoproj/argo-cd/tree/stable/manifests) (`install.yaml`, `core-install.yaml`, `ha/`). Declarative in-cluster config (repos, clusters, RBAC ConfigMaps): [Declarative Setup](https://argo-cd.readthedocs.io/en/stable/operator-manual/declarative-setup/).

## Exact schema

**Preferred live lookup:** MCP **`flux-schema-catalog`** (`https://schemas.fluxoperator.dev/mcp`) — ecosystem CRD catalog for agents (Kubernetes, Flux, Argo, Gateway API, cert-manager, …), rebuilt daily, no cluster ([agents](https://schemas.fluxoperator.dev/agents/), [browse](https://schemas.fluxoperator.dev/)). `grep_catalog` then `get_schema` with exact `kind` + `apiVersion` (example: `kind=Application`, `apiVersion=argoproj.io/v1alpha1`). Not the Flux Operator cluster MCP.

Pin human docs and GitHub CRD YAML to the **same Argo CD version** you run (`stable` below is the current stable docs/tag — swap for `v2.x` / `v3.x` as installed).

| Kind | Human spec (all fields) | OpenAPI CRD (install this) | Go types |
|------|-------------------------|----------------------------|----------|
| Application | [Application Specification](https://argo-cd.readthedocs.io/en/stable/user-guide/application-specification/) | [`manifests/crds/application-crd.yaml`](https://github.com/argoproj/argo-cd/blob/stable/manifests/crds/application-crd.yaml) | [`pkg/apis/application/v1alpha1/types.go`](https://github.com/argoproj/argo-cd/blob/stable/pkg/apis/application/v1alpha1/types.go) `Application` / `ApplicationSpec` |
| AppProject | [Project Specification](https://argo-cd.readthedocs.io/en/stable/operator-manual/project-specification/) | [`manifests/crds/appproject-crd.yaml`](https://github.com/argoproj/argo-cd/blob/stable/manifests/crds/appproject-crd.yaml) | same package, `AppProject` |
| ApplicationSet | [ApplicationSet Specification](https://argo-cd.readthedocs.io/en/stable/operator-manual/applicationset/applicationset-specification/) | [`manifests/crds/applicationset-crd.yaml`](https://github.com/argoproj/argo-cd/blob/stable/manifests/crds/applicationset-crd.yaml) | same package, `ApplicationSet` |

CRD directory: [`manifests/crds/`](https://github.com/argoproj/argo-cd/tree/stable/manifests/crds). Helm chart copies (not source of truth): [argo-helm `charts/argo-cd/templates/crds/`](https://github.com/argoproj/argo-helm/tree/main/charts/argo-cd/templates/crds).

On a cluster that already has the CRDs:

```bash
kubectl explain application.spec --api-version=argoproj.io/v1alpha1
kubectl explain application.spec.source
kubectl explain application.spec.syncPolicy
kubectl explain appproject.spec
kubectl explain applicationset.spec
kubectl explain applicationset.spec.template.spec
```

Upstream samples (copy structure, not their `HEAD` prod habits): [argocd-example-apps](https://github.com/argoproj/argocd-example-apps), [ApplicationSet examples](https://github.com/argoproj/argo-cd/tree/stable/applicationset/examples).

## Patterns

Pick **one** bootstrap pattern per management cluster. Official cluster guide: [Cluster Bootstrapping](https://argo-cd.readthedocs.io/en/stable/operator-manual/cluster-bootstrapping/) (ApplicationSet + cluster labels **recommended**; App of Apps is **admin-only**). Use-cases: [ApplicationSet Use Cases](https://argo-cd.readthedocs.io/en/stable/operator-manual/applicationset/Use-Cases/). Generator index: [Generators](https://argo-cd.readthedocs.io/en/stable/operator-manual/applicationset/Generators/).

| Pattern | When | Not when |
|---------|------|----------|
| **Leaf Application** | One chart or overlay → one namespace | Many envs/clusters (you will copy-paste YAML) |
| **App of Apps** | Tiny, admin-owned bootstrap tree of Application YAML in git | Tenant self-service; anyone can PR `project` / `destination` |
| **ApplicationSet + git directories** | One app per overlay folder in a monorepo | Destinations must stay admin-fixed (put those in `template`) |
| **ApplicationSet + cluster labels** | New labeled cluster should get a known addon/workload set | You have one cluster forever |
| **Matrix (git × clusters)** | Same overlays onto every matching cluster | More than two child generators (matrix is pairwise only) |
| **Two-layer (platform + product)** | Cluster addons vs team apps, different projects and prune rules | One Application that owns both `kube-system` and product namespaces |
| **Pull-request previews** | Ephemeral env per open PR | Prod; templated `project`; secrets in the preview namespace |
| **Multi-source Application** | Chart from helm repo + values from git | Two Helm charts fighting; use two Applications instead |
| **Hub-and-spoke** | One Argo CD (hub) syncs many workload clusters | Per-cluster Argo CD you cannot operate |

Hub: Argo CD and Application/ApplicationSet CRs live on the **management** cluster; `destination.name` is a registered spoke. Do not install a second Argo CD on the spoke for the same apps.

### Leaf Application

One deployable, one Application. Copy [Application — Kustomize](#application--kustomize-overlay) or [Helm](#application--helm-chart). Blast radius = that namespace.

### App of Apps (admin-only)

Parent Application whose `path` is a directory of **child Application** manifests (destination `in-cluster` / `argocd`). Official warning: only admins may push to that repo; review every `project` field — a project that can write the `argocd` namespace is cluster-admin ([Cluster Bootstrapping — App Of Apps](https://argo-cd.readthedocs.io/en/stable/operator-manual/cluster-bootstrapping/)).

```text
gitops/apps/                  # parent Application path
├── root.yaml                 # optional; often applied once by hand / bootstrap
├── platform.yaml             # child Application → addons
└── checkout.yaml             # child Application → product
```

Sample parent: [Root “app of apps”](#root-app-of-apps-small-bootstrap-only). Prefer ApplicationSet once children are generated (cells, clusters). Do not nest App of Apps more than **one** level.

### ApplicationSet — git directories (monorepo cells)

One Application per `overlays/*` folder. Sample: [ApplicationSet — git generator](#applicationset--git-generator-one-app-per-overlay). Docs: [Git generator](https://argo-cd.readthedocs.io/en/stable/operator-manual/applicationset/Generators-Git/).

Keep `template.spec.project`, `destination.name`, and `destination.namespace` **fixed or tightly templated from directory name** — not from untrusted files.

### ApplicationSet — cluster labels (recommended bootstrap)

Label each registered cluster Secret (`env`, `region`, `type=workload`). Matching ApplicationSets create Applications when the cluster is added; removing the cluster removes the generated apps if `applicationsSync` allows delete. Docs: [Cluster generator](https://argo-cd.readthedocs.io/en/stable/operator-manual/applicationset/Generators-Cluster/).

```yaml
apiVersion: argoproj.io/v1alpha1
kind: ApplicationSet
metadata:
  name: platform-addons
  namespace: argocd
spec:
  goTemplate: true
  goTemplateOptions: ["missingkey=error"]
  generators:
    - clusters:
        selector:
          matchLabels:
            type: workload
            env: prod
  syncPolicy:
    applicationsSync: create-update
  template:
    metadata:
      name: '{{.nameNormalized}}-addons'
    spec:
      project: platform
      source:
        repoURL: https://github.com/example/gitops.git
        targetRevision: v1.4.2
        path: manifests/platform/overlays/prod
      destination:
        name: '{{.name}}'
        namespace: argocd-addons
      syncPolicy:
        syncOptions:
          - ServerSideApply=true
```

### Matrix — overlay × cluster

Pairwise only. Typical: git directories × labeled clusters. Docs: [Matrix generator](https://argo-cd.readthedocs.io/en/stable/operator-manual/applicationset/Generators-Matrix/).

```yaml
apiVersion: argoproj.io/v1alpha1
kind: ApplicationSet
metadata:
  name: checkout-fleet
  namespace: argocd
spec:
  goTemplate: true
  goTemplateOptions: ["missingkey=error"]
  generators:
    - matrix:
        generators:
          - git:
              repoURL: https://github.com/example/gitops.git
              revision: v1.4.2
              directories:
                - path: manifests/checkout/overlays/*
          - clusters:
              selector:
                matchLabels:
                  type: workload
                  region: eu
  syncPolicy:
    applicationsSync: create-update
  template:
    metadata:
      name: 'checkout-{{.path.basename}}-{{.nameNormalized}}'
    spec:
      project: checkout
      source:
        repoURL: https://github.com/example/gitops.git
        targetRevision: v1.4.2
        path: '{{.path.path}}'
      destination:
        name: '{{.name}}'
        namespace: 'checkout-{{.path.basename}}'
      syncPolicy:
        syncOptions:
          - CreateNamespace=true
```

Do not nest matrix/merge more than once. Two git children need `pathParamPrefix` on at least one.

### Two-layer: platform vs product

| Layer | Lives in | Project | Auto-prune |
|-------|----------|---------|------------|
| Platform (ingress, certs, External Secrets, policy) | `manifests/platform/` | `platform` | After the layer owns those namespaces |
| Product (checkout, billing, …) | `manifests/<team>/` | per-team AppProject | Per app, never across layers |

Two ApplicationSets (or App of Apps children), not one Application that syncs both. Platform waves: CRDs/namespaces negative, controllers `0`, products later. Product apps must not whitelist cluster-scoped `*` in their AppProject.

### Pull-request previews

Ephemeral Application per open PR; deleted when the PR closes. Auto-sync + prune **only** here. Docs: [Pull Request generator](https://argo-cd.readthedocs.io/en/stable/operator-manual/applicationset/Generators-Pull-Request/). Admins only; do not template `project`.

```yaml
apiVersion: argoproj.io/v1alpha1
kind: ApplicationSet
metadata:
  name: checkout-preview
  namespace: argocd
spec:
  goTemplate: true
  goTemplateOptions: ["missingkey=error"]
  generators:
    - pullRequest:
        github:
          owner: example
          repo: gitops
          tokenRef:
            secretName: github-token
            key: token
          labels:
            - preview
        requeueAfterSeconds: 300
  template:
    metadata:
      name: 'checkout-pr-{{.number}}'
    spec:
      project: checkout-preview
      source:
        repoURL: https://github.com/example/gitops.git
        targetRevision: '{{.head_sha}}'
        path: manifests/checkout/overlays/dev
      destination:
        name: nonprod-east
        namespace: 'checkout-pr-{{.number}}'
      syncPolicy:
        automated:
          prune: true
          selfHeal: true
        syncOptions:
          - CreateNamespace=true
```

### Multi-source Application

One Application, several `spec.sources` (Helm chart repo + values from git, or git + extra ref). Docs: [Multiple Sources](https://argo-cd.readthedocs.io/en/stable/user-guide/multiple-sources/). Use `$ref` / `ref:` as documented there — do not invent a second Helm release in the same Application.

```yaml
spec:
  sources:
    - repoURL: https://github.com/example/gitops.git
      targetRevision: v1.4.2
      ref: values
    - repoURL: https://charts.example.com
      chart: checkout
      targetRevision: 1.4.2
      helm:
        valueFiles:
          - $values/manifests/checkout/overlays/prod/values.yaml
  destination:
    name: prod-east
    namespace: checkout
```

### Self-service (restricted template)

Tenants may change **source path/repo** via git files; admins lock `project`, cluster, and namespace in the ApplicationSet `template`. Do **not** let tenants PR raw Application YAML (App of Apps) — that is the failure mode in [Use Cases](https://argo-cd.readthedocs.io/en/stable/operator-manual/applicationset/Use-Cases/).

```yaml
generators:
  - git:
      repoURL: https://github.com/example/gitops.git
      revision: v1.4.2
      files:
        - path: teams/*/config.json
template:
  spec:
    project: team-a                 # locked
    source:
      repoURL: '{{.app.source}}'    # tenant-controlled
      targetRevision: '{{.app.revision}}'
      path: '{{.app.path}}'
    destination:
      name: prod-east               # locked
      namespace: team-a             # locked
```

## Sample manifests

Fail-closed: no auto-prune, named destination cluster, pinned `targetRevision`. Applications live in `argocd` unless you enabled apps-in-any-namespace.

### AppProject

```yaml
apiVersion: argoproj.io/v1alpha1
kind: AppProject
metadata:
  name: checkout
  namespace: argocd
spec:
  description: Checkout cell — prod cluster only
  sourceRepos:
    - https://github.com/example/gitops.git
  destinations:
    - name: prod-east
      namespace: checkout
  clusterResourceWhitelist:
    - group: ""
      kind: Namespace
  namespaceResourceBlacklist:
    - group: ""
      kind: ResourceQuota
  orphanedResources:
    warn: true
  roles:
    - name: read-only
      description: View apps in this project
      policies:
        - p, proj:checkout:read-only, applications, get, checkout/*, allow
      groups:
        - checkout-viewers
```

### Application — Kustomize overlay

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: checkout-prod
  namespace: argocd
  # Omit resources-finalizer unless uninstall should cascade-delete cluster objects.
spec:
  project: checkout
  source:
    repoURL: https://github.com/example/gitops.git
    targetRevision: v1.4.2          # tag or SHA in prod; not HEAD
    path: manifests/checkout/overlays/prod
  destination:
    name: prod-east                 # registered cluster name, not a raw API URL
    namespace: checkout
  syncPolicy:
    syncOptions:
      - CreateNamespace=true
      - ServerSideApply=true
    retry:
      limit: 3
      backoff:
        duration: 5s
        factor: 2
        maxDuration: 3m
  ignoreDifferences:
    - group: admissionregistration.k8s.io
      kind: MutatingWebhookConfiguration
      jsonPointers:
        - /webhooks/0/clientConfig/caBundle
```

### Application — Helm chart

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: checkout-prod
  namespace: argocd
spec:
  project: checkout
  source:
    repoURL: https://github.com/example/gitops.git
    targetRevision: v1.4.2
    path: charts/checkout
    helm:
      releaseName: checkout
      valueFiles:
        - values.yaml
        - ../../manifests/checkout/overlays/prod/values.yaml
  destination:
    name: prod-east
    namespace: checkout
  syncPolicy:
    syncOptions:
      - CreateNamespace=true
      - ServerSideApply=true
```

Do not set `spec.source.helm` **and** point `path` at a Kustomize overlay that also runs `helmCharts`. One renderer per app.

### ApplicationSet — git generator (one app per overlay)

```yaml
apiVersion: argoproj.io/v1alpha1
kind: ApplicationSet
metadata:
  name: checkout-cells
  namespace: argocd
spec:
  goTemplate: true
  goTemplateOptions: ["missingkey=error"]
  generators:
    - git:
        repoURL: https://github.com/example/gitops.git
        revision: v1.4.2
        directories:
          - path: manifests/checkout/overlays/*
  syncPolicy:
    applicationsSync: create-update   # not delete until you intend uninstall
  template:
    metadata:
      name: 'checkout-{{.path.basename}}'
    spec:
      project: checkout
      source:
        repoURL: https://github.com/example/gitops.git
        targetRevision: v1.4.2
        path: '{{.path.path}}'
      destination:
        name: prod-east
        namespace: 'checkout-{{.path.basename}}'
      syncPolicy:
        syncOptions:
          - CreateNamespace=true
```

Hard-code `template.spec.project`. A templated project is an ApplicationSet security footgun ([ApplicationSet Security](https://argo-cd.readthedocs.io/en/stable/operator-manual/applicationset/Security/)).

### Root “app of apps” (small bootstrap only)

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: root
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/example/gitops.git
    targetRevision: v1.4.2
    path: gitops/apps
  destination:
    name: in-cluster
    namespace: argocd
  syncPolicy:
    syncOptions:
      - ServerSideApply=true
```

Prefer ApplicationSet once the set is generated (cells, clusters, tenants).

## Source of truth

```text
gitops/
├── apps/                 # Application / ApplicationSet (cluster bootstrap)
│   ├── root.yaml         # App of Apps or ApplicationSet
│   └── workspaces/
├── projects/             # AppProject (destinations, source repos, roles)
└── manifests/            # Helm charts / Kustomize overlays / plain YAML
    └── checkout/
        ├── base/
        └── overlays/prod/
```

- Argo CD Applications live in git and are applied by a root app or ApplicationSet — not created only in the UI.
- One Application ≈ one deployable (one Helm release **or** one Kustomize overlay **or** one directory). Do not cram unrelated workloads into one app so prune/sync-wave blast radius stays small.
- `spec.source` pin: `targetRevision` to a tag, release branch, or commit SHA for prod. `HEAD` / `main` auto-sync is for lower envs.
- Helm vs Kustomize: set `spec.source.helm` **or** point `path` at an overlay. Do not render Helm in CI *and* let Argo CD re-render different values.

## AppProject (tenancy)

- Projects bound **allowed** source repos, destination clusters/namespaces, and resource kinds.
- Prod destinations are a separate project from sandbox. Deny `*` cluster + `*` namespace on a team project.
- RBAC on the project (`roles.groups`) — not cluster-admin for every syncer.
- `orphanedResources.warn` (then deny) so objects not in git show up.

## Application spec (fail-closed)

| Field | Practice |
|-------|----------|
| `syncPolicy.automated` | Off until the rendered diff is boring. Then enable with care. |
| `automated.prune` | Off until the app owns the whole namespace/set. Prune deletes extras. |
| `automated.selfHeal` | On only after prune policy is settled; it reverts break-glass. |
| `syncOptions` | `CreateNamespace=true` only when the app may own that namespace. `ServerSideApply=true` for CRDs / large objects. `RespectIgnoreDifferences=true` when you set `ignoreDifferences`. |
| `retry` | Bounded; do not infinite-sync a failing hook. |
| `ignoreDifferences` | Only generated/status fields (e.g. `caBundle`, HPA current replicas). Ignoring `spec` hides drift. |
| `destination` | Prefer cluster `name` registered in Argo CD over a raw API URL. |

Finalizer `resources-finalizer.argocd.argoproj.io` makes Application delete **cascade** to cluster resources. Omit it unless that is the intended uninstall path; confirm before deleting a prod Application.

## ApplicationSet

Use ApplicationSet instead of copy-pasted Applications for many clusters/envs.

- **git** generator: one app per overlay directory.
- **list** / **cluster** / **matrix**: env × cluster. Keep the matrix readable; a 50-cell implicit matrix is a blast-radius trap.
- `syncPolicy.applicationsSync`: `create-update` until you explicitly want ApplicationSet to **delete** Applications (and maybe cluster resources).
- Progressive sync (`strategy.rollingSync`) for wave-by-wave cluster rollouts — not a silent full-fleet sync.

App of Apps is fine for a **small** bootstrap tree. Prefer ApplicationSet when the set is generated (tenants, cells, clusters).

## Sync order and hooks

- `argocd.argoproj.io/sync-wave`: CRDs/namespaces first (negative wave), workloads `0`, Jobs/tests later.
- Argo hooks (`PreSync`, `PostSync`, `SyncFail`) over Helm hooks when Argo CD owns the app (Helm hooks race the controller).
- Hooks must be idempotent Jobs with a deadline. A stuck PreSync Job blocks every deploy.
- Health: rely on built-in checks; add `argocd.argoproj.io/hook` + custom health Lua only when a CR never reports ready.

## Secrets and credentials

- No Secret manifests with data in git. External Secrets, Sealed Secrets, or a CSI driver.
- Repo access: deploy key or GitHub App, least scope, per repo or org read-only. Do not put a PAT in the Application YAML.
- Cluster add: least-privilege `argocd-manager` equivalent; not cluster-admin if the project only ships namespaced apps.

## Promotion

- **Same git, different revision:** promote by merging/tagging into the prod overlay’s `targetRevision` (or moving an image tag in the overlay).
- **Same overlay, different values:** `values-prod.yaml` or Kustomize overlay — not a second copy of the chart.
- Preview apps (ApplicationSet PR generator) get auto-sync + auto-delete; prod does not.
- Image Updater: extra controller that writes git or mutates tags. Treat it as a deploy pipeline with blast radius; pin prod if you cannot explain who bumped the tag.

## Shift-left (before merge)

```bash
# Render what Argo CD will apply (match source type)
helm template APP charts/foo -f overlays/prod/values.yaml | kubeconform -strict -ignore-missing-schemas
kustomize build overlays/prod | kubeconform -strict -ignore-missing-schemas
```

- `argocd app diff APP` (read-only) against a **non-prod** or after the PR render. Do not `app sync` prod from a laptop to “just see”.
- CI: render + schema + policy. Argo CD applies the **already reviewed** git revision.
- Workflow YAML for that CI lives in **gh-actions**, not this reference.

## Live cluster

| Need | Do |
|------|----|
| Drift | `argocd app diff`; fix **git**, let selfHeal or sync apply |
| Incident rollback | Revert the git revision (or pin `targetRevision` to last good); do not `kubectl rollout undo` as the lasting fix |
| Break-glass | Sync windows / disable auto-sync; document; restore git |
| Outage | Revert or pin `targetRevision` in git before editing this Application |

Never `argocd app delete` prod with cascade unless uninstall is the task and the finalizer is understood.

## Anti-patterns

- UI-only Applications with no git
- Auto-sync + prune on an app that does not own the namespace
- `targetRevision: HEAD` on prod
- `ignoreDifferences` on `spec` to silence a failing sync
- Helm hooks **and** Argo waves on the same objects
- Two controllers (Argo CD + Flux, or Argo CD + laptop helm) on one set of labels
- Cluster-admin AppProject for an app team
- Secrets in the Application parameters
- Templated `template.spec.project` on ApplicationSet
- Nested App of Apps more than one level
- One Application that owns both platform addons and product namespaces
- Matrix of three child generators (pairwise only)
