# Helm chart practices

Load with `/gitops` when the change is a chart, `values.yaml`, library chart, or `helm template`/`helm lint` seam. Cluster apply belongs in GitOps ([argocd.md](argocd.md)), not `helm upgrade` from a laptop. HCL modules and Stacks stay in **terraform-hcl**. For Kubernetes object fields in templates, look up the CRD via MCP **flux-schema-catalog** (`get_schema`) — do not invent apiVersions.

## Layout

```text
chart/
├── Chart.yaml          # apiVersion: v2, semver version + appVersion
├── Chart.lock          # commit with Chart.yaml when using dependencies
├── values.yaml         # documented defaults only
├── values.schema.json  # optional; fail closed on required keys
├── templates/
│   ├── _helpers.tpl
│   ├── NOTES.txt
│   └── *.yaml
├── charts/             # vendored deps (or leave empty + Chart.lock)
└── crds/               # CRDs install once; Helm does not upgrade these
```

- One chart = one workload family. Umbrella charts that only wrap subcharts with no extra logic are wrappers — flatten or use Argo CD Applications.
- Library charts (`type: library`) hold helpers/`_*.tpl` only. No deployable templates.
- Pin **chart** versions (`1.2.3`, not `~1` / `latest`). Pin **image** tags to digest when the registry allows.
- `appVersion` is documentation, not a deploy pin. Put the image tag in values.

## Values

- Defaults in `values.yaml`. Env/cell overlays in Git (`values-prod.yaml`, or Kustomize/Argo Helm parameters) — not copy-pasted charts.
- Secrets never in values committed to git. Use External Secrets / sealed secrets / a CSI driver; reference the Secret name.
- Prefer a small values surface. Nested maps nobody sets are speculative options (Simplicity Ladder: skip).
- `required` / `values.schema.json` for keys that must exist (image, replica bounds, ingress host).
- Do not `lookup` live cluster objects in templates. It makes `helm template` and Argo CD dry-run environment-dependent.

## Templates

- `helm.sh/chart`, `app.kubernetes.io/name`, `app.kubernetes.io/instance`, `app.kubernetes.io/managed-by` on every object.
- Selector labels are immutable. Changing `app.kubernetes.io/name` on a Deployment selector forces a replace.
- `tpl` only on values you control. Never `tpl` raw user YAML into the template engine.
- `fail` early on impossible combos (HPA + `replicas` both set, ingress without host).
- Hooks (`pre-install`, `pre-upgrade`, Job hooks): give `hook-delete-policy` and a timeout. Prefer Argo CD sync waves/hooks when GitOps owns the app ([argocd.md](argocd.md)).
- Jobs/hooks must be idempotent. A hook that cannot re-run blocks every upgrade.
- CRDs: ship in `crds/` for first install, or a dedicated CRD chart. Do not put CRDs in `templates/` unless you accept Helm will not upgrade them cleanly.

## Dependencies

- Declare in `Chart.yaml` `dependencies:` with **version** and **repository** (OCI or HTTPS). Commit `Chart.lock`.
- `helm dependency update` in CI or a vendored `charts/` directory — not at apply time on the cluster.
- OCI: `oci://…` repo + explicit version. Authenticate in CI/GitOps, not with a long-lived robot token in the chart.

## Shift-left (before merge)

```bash
helm lint path/to/chart -f values.yaml -f values-prod.yaml
helm template release path/to/chart -f values.yaml --kube-version "$SERVER_VER" | kubeconform -strict -ignore-missing-schemas
helm unittest path/to/chart   # if the repo already uses it
```

- Render **every** overlay you ship (dev/stage/prod). A chart that lints on defaults can still fail prod values.
- Diff the rendered manifests (`helm template` both sides), not only `Chart.yaml`.
- Policy: `conftest` / Kyverno against **rendered** YAML, not the chart source.

## GitOps vs CLI

| Action | Use |
|--------|-----|
| Change chart or values | PR; Argo CD syncs ([argocd.md](argocd.md)) |
| `helm upgrade --install` against prod | Only if GitOps is not the source of truth; still `--dry-run` + reviewed diff |
| `--force` / `--recreate-pods` | Last resort; it hides failed three-way merges |
| `--wait --atomic` | Laptop/CI one-shots; Argo CD uses its own sync/rollback |

Do not `helm uninstall` a release Argo CD still owns — you will fight the controller.

## Anti-patterns

- `latest` image or chart version
- Secrets, kubeconfigs, or cloud keys in values
- `lookup` / live `helm get` in templates
- One mega-chart for unrelated workloads
- Editing live releases (`helm get manifest` → kubectl) instead of git
- Helm as a generic YAML preprocessor when Kustomize overlays would be smaller ([kustomize.md](kustomize.md))
