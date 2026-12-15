# Kustomize overlay practices

Load with `/gitops` when the change is `kustomization.yaml`, overlays, patches, or `kustomize build`. Helm charts: [helm.md](helm.md). Cluster sync: [argocd.md](argocd.md). For resource field names, look up the CRD via MCP **flux-schema-catalog** (`get_schema`).

## Layout

```text
deploy/
├── base/
│   ├── kustomization.yaml
│   └── deploy.yaml
├── components/          # optional reusable fragments (sidecars, PDB)
│   └── observability/
│       └── kustomization.yaml
└── overlays/
    ├── dev/
    ├── staging/
    └── prod/
        ├── kustomization.yaml
        └── replica-patch.yaml
```

- **base** is the common desired state. Overlays add env-specific patches, images, and replicas.
- One overlay per destination (cluster × env × cell), not a pile of commented YAML.
- `components:` for optional cross-cutting bits reused by several overlays. Do not duplicate a component into every overlay.
- Do not fork the whole base per env. If two overlays diverge past patches, split bases.

## kustomization.yaml

Use `apiVersion: kustomize.config.k8s.io/v1beta1` (resources) or `v1alpha1` for components.

Typical fields:

| Field | Use |
|-------|-----|
| `resources` | Local files, dirs, or **pinned** remote refs (`?ref=v1.2.3`) |
| `components` | Reusable fragments |
| `namespace` | Set once per overlay; do not also hardcode namespace in every object unless required |
| `namePrefix` / `nameSuffix` | Rare; they rewrite names and break references unless Kustomize sees them |
| `images` | Pin newName/newTag/digest here, not by editing base YAML |
| `labels` / `commonAnnotations` | Metadata. **Do not** use `commonLabels` to inject **selector** labels on existing Deployments (immutable) |
| `configMapGenerator` / `secretGenerator` | Prefer generators + hash suffix so pods roll on data change |
| `replacements` | Copy a field (image, name) — **vars are deprecated; do not add new vars** |
| `patches` | Strategic-merge or JSON 6902 with an explicit `target` |

Remote bases: pin `ref` (tag or commit). Floating `ref=main` is `latest`.

## Patches

- Strategic-merge for adding/overriding maps and containers you own.
- JSON 6902 (`op: replace|add|remove`) for a single field (replica count, a probe).
- Always set `target:` (`group`, `version`, `kind`, `name`). Untargeted patches silently no-op or hit the wrong object.
- Patch **lists** (containers, env) by name; do not replace the whole list unless you mean to drop items.
- Keep patches small and named (`replica-patch.yaml`, `pdb.yaml`). A 400-line overlay patch is a fork.

## Generators

- `configMapGenerator` / `secretGenerator` with files or literals. Commit the **source** files; let the hash suffix roll pods.
- `generatorOptions.disableNameSuffixHash: true` only when a stable name is required (and then you must trigger rolls another way).
- Do not commit raw Kubernetes Secrets. Generate from sealed/external secret CRs, or reference a cluster Secret created out of band.

## Helm + Kustomize

Prefer **one** renderer per app:

| Approach | When |
|----------|------|
| Helm chart, values per env | Chart is the unit; Argo CD Helm source ([helm.md](helm.md), [argocd.md](argocd.md)) |
| Kustomize overlays on plain YAML | You own the manifests |
| `helmCharts:` inflator | Last resort. Pin `version`, lock repo, still run `kustomize build` in CI. Argo CD natively renders Helm — do not double-render unless you must patch third-party charts |

`kustomize build --enable-helm` on a laptop is not the GitOps source of truth unless the same command is what Argo CD / CI runs.

## Shift-left (before merge)

```bash
kustomize build overlays/prod | kubeconform -strict -ignore-missing-schemas
kustomize build overlays/prod | kyverno apply policy/ --resource -
# or: kubectl kustomize overlays/prod
```

Build **each** overlay you ship. Diff rendered YAML (`kustomize build` both revisions), not only the patch files.

`kustomize build --load-restrictor LoadRestrictionsRootOnly` (default) — do not weaken it to reach files outside the overlay root.

## GitOps vs CLI

- `kubectl apply -k overlays/prod` is an out-of-band mutate if Argo CD owns the app. Use it for break-glass only; record the drift.
- Argo CD `spec.source.path` should point at the **overlay** directory, not `base/`.
- Prune is only safe when the overlay is the complete desired set (no objects created by hand in that namespace).

## Anti-patterns

- Copy-paste `base/` into `overlays/prod/`
- New `vars:` (deprecated)
- `commonLabels` on selector-bound workloads
- Unpinned remote bases
- Secrets as plain `secretGenerator` literals in git
- Editing live objects; overlay no longer matches the cluster
- Using Kustomize to rewrite a Helm chart you also let Argo CD render (two sources of truth)
