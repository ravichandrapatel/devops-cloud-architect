# devops-cloud-architect

Portable **Agent Plugins**-style package: one source tree, host layouts produced
by `scripts/package.sh`. Do not keep a second Copilot copy of commands or agents.

## Layout

```text
devops-cloud-architect/
├── AGENTS.md                   # maintainer guidance for coding agents (not a plugin component)
├── plugin.json                 # Agent Plugins 1.0 (portable)
├── .cursor-plugin/plugin.json  # Cursor
├── .claude-plugin/plugin.json  # Claude Code / Cowork
├── .codex-plugin/plugin.json   # Codex compatibility
├── docs/github-copilot-vscode.md
├── .mcp.json                   # MCP / connectors (Cursor / Claude / Codex)
├── mcp.json                    # Same servers, Agent Plugins 1.0 (Copilot)
├── mcp-servers/sonarqube/      # GET-only SonarQube analysis MCP (stdio)
├── LICENSE
├── skills/<name>/
│   ├── SKILL.md
│   ├── agents/openai.yaml      # ChatGPT / Codex UI metadata
│   ├── scripts/
│   └── references/
├── commands/                   # slash commands (source of truth)
├── agents/                     # host subagents (researcher, sonar-triage)
├── hooks/
│   ├── hooks.json              # Cursor / Codex postToolUse (python3)
│   ├── claude-hooks.json       # Claude Code PostToolUse
│   └── scripts/post_tool_hook.py  # GHA rules + terraform fmt -check
└── scripts/
    ├── validate.sh
    ├── package.sh              # emit zip per host
    └── package.py
```

`com.github.copilot/` is **generated** (`package.sh --target copilot` or `--stage`):
commands copied, `agents/*.md` → `*.agent.md`, hooks rewritten
with `${PLUGIN_ROOT}`. Do not edit that directory. `--target ap` is spec-strict
(no `commands/`, `agents/`, or `hooks/` at the zip root).

Functional folders stay at the **plugin root** (not nested under manifest dirs).
Docs MCPs are third-party remotes in `.mcp.json`. The only in-plugin MCP is
`mcp-servers/sonarqube` (quality gates / scanners, GET-only).

## MCP installation

[`.mcp.json`](.mcp.json) wires **docs-only** third-party MCP servers (no cloud mutation / resource-control tools).

| Server key | Purpose | Runtime |
|------------|---------|---------|
| `terraform` | HashiCorp Terraform registry docs | Go binary `terraform-mcp-server` |
| `aws-knowledge` | Official AWS docs / knowledge | HTTPS — no creds |
| `azure-docs` | Official Microsoft Learn / Azure docs | HTTPS — no creds |
| `gcp-docs` | Official Google Developer Knowledge (incl. docs.cloud.google.com) | HTTPS — `GOOGLE_API_KEY` |
| `flux-schema-catalog` | Kubernetes + CNCF CRD JSON Schema for agents (no cluster) | HTTPS — no creds |
| `terragrunt-docs` | Official Terragrunt docs, CLI reference, patterns | HTTPS — no creds |
| `sonarqube` | Quality gates, issues, scanner CE tasks (not `/api/system`) | Python 3 + `mcp==2.3.0` stdio — `SONAR_HOST_URL` / `SONAR_TOKEN` |

Root `mcp.json` is always-on for the whole plugin (Agent Plugins 1.0 injects every server schema). Defaults: Terraform registry + AWS/Azure/GCP docs + Flux Schema catalog + Terragrunt docs + Sonar. Kubernetes GitMCP and Red Hat docs stay **optional** (`/mcp`, sections 7–8). `sonarqube` stays in root so Copilot **sonar-triage** can call it. For a single-cloud repo, disable unused remotes in a user MCP overlay rather than growing plugin `mcp.json`.

### Prerequisites

- [Go](https://go.dev/dl/) (Terraform MCP only)
- Outbound HTTPS to the remote MCP hosts below
- Host must support **remote/HTTP** MCP (Cursor and most current agents do)
- `GOOGLE_API_KEY` in the agent host environment for `gcp-docs` (see `.env.example`)
- Python 3.10+ on PATH for `sonarqube` (`run.sh` creates the venv and installs `mcp==2.3.0`); `SONAR_HOST_URL` + `SONAR_TOKEN` (optional `SONAR_ORGANIZATION` on SonarCloud)

### 1. Terraform MCP (Go binary)

```bash
go install github.com/hashicorp/terraform-mcp-server/cmd/terraform-mcp-server@latest
export PATH="$(go env GOPATH)/bin:$PATH"
terraform-mcp-server --help
```

No TFE token required for public registry documentation.

**Optional Docker instead of Go:** replace the `terraform` entry in `.mcp.json` with:

```json
{
  "command": "docker",
  "args": ["run", "-i", "--rm", "hashicorp/terraform-mcp-server:1.5.0"]
}
```

### 2. AWS Knowledge MCP (remote — preferred, no `uvx`)

Fully managed AWS MCP for documentation and related knowledge. **No AWS account, no credentials, no local binary.** Wired in `.mcp.json` as:

```json
"aws-knowledge": {
  "type": "http",
  "url": "https://knowledge-mcp.global.api.aws"
}
```

### 3. AWS docs alternatives (only if you cannot use remote HTTP)

| Option | When to use | Config sketch |
|--------|-------------|----------------|
| **Remote Knowledge MCP** (default here) | Host supports HTTP MCP | `url: https://knowledge-mcp.global.api.aws` |
| **Local docs MCP via `uvx`** | Official local stdio package | `uvx awslabs.aws-documentation-mcp-server@1.2.7` |
| **Local docs MCP via Docker** | Prefer containers over `uv` | Build image from [awslabs/mcp](https://github.com/awslabs/mcp/tree/main/src/aws-documentation-mcp-server), then `docker run -i --rm ...` |
| **`uv` tool run (Windows-style)** | Same package without `uvx` shorthand | `uv tool run --from awslabs.aws-documentation-mcp-server@1.2.7 ...` |

You do **not** need `uvx` for the default `aws-knowledge` entry. Use `uvx` only if you switch to the local `awslabs.aws-documentation-mcp-server`.

### 4. Azure / Microsoft Learn MCP (official remote, no creds)

Official Microsoft Learn docs MCP (covers Azure and other Microsoft docs). Tools include `microsoft_docs_search`, `microsoft_docs_fetch`, `microsoft_code_sample_search`. **Unauthenticated.**

```json
"azure-docs": {
  "type": "http",
  "url": "https://learn.microsoft.com/api/mcp"
}
```

Do **not** confuse with **Azure MCP Server** (`Azure.Mcp.Server`) — that talks to live Azure resources and needs Entra ID. Keep it out of this docs-only plugin config.

### 5. GCP / Google Developer Knowledge MCP (official remote)

Official Google docs corpus MCP (includes `docs.cloud.google.com`, Firebase, etc.). Tools: `search_documents`, `get_documents`, `answer_query`. Needs a Google API key in `X-Goog-Api-Key` (Cursor: `${env:GOOGLE_API_KEY}`).

```json
"gcp-docs": {
  "type": "http",
  "url": "https://developerknowledge.googleapis.com/mcp",
  "headers": {
    "X-Goog-Api-Key": "${env:GOOGLE_API_KEY}"
  }
}
```

Export `GOOGLE_API_KEY` where the IDE process can see it (launch Cursor from a shell that has it, or set a system env). Do **not** commit the key. Product MCPs (`compute.googleapis.com/mcp`, GKE, etc.) are resource APIs — not wired here.

### 6. Kubernetes / CRD schemas (`flux-schema-catalog`, wired)

[Flux Schema MCP](https://schemas.fluxoperator.dev/agents/) is the catalog **for AI agents**: thousands of JSON Schemas extracted from upstream CRDs, rebuilt daily, no cluster, no auth. Operated by the Flux Operator team ([announcement](https://fluxcd.io/blog/2026/07/flux-schema-validation/), [catalog](https://github.com/fluxcd/flux-schema/blob/main/catalog/README.md)). Browse: [schemas.fluxoperator.dev](https://schemas.fluxoperator.dev/).

It is **not** Flux-only. The ecosystem catalog covers Kubernetes built-ins plus CNCF and cloud operators (on the order of **7k+ kinds / 9k+ schemas**). Agents should `grep_catalog` then `get_schema(kind, apiVersion)` instead of inventing fields.

| Family (examples) | Projects / kinds |
|-------------------|------------------|
| **Platform** | Kubernetes core (`Pod`, `Deployment`, …), OpenShift |
| **GitOps / orchestration** | Flux (`GitRepository`, `Kustomization`, `HelmRelease`, …), Flagger, Flux Operator, **Argo** (Application, ApplicationSet, …), Knative, Gateway API, Istio, KEDA, Karpenter |
| **Provisioning** | Cluster API, cert-manager, Crossplane, Kyverno, External Secrets |
| **Runtime** | Cilium, Calico, Longhorn, Rook, Velero |
| **Observability** | Prometheus Operator, Grafana Operator, Loki, Fluent |

Wired in `.mcp.json` / `mcp.json`:

```json
"flux-schema-catalog": {
  "type": "http",
  "url": "https://schemas.fluxoperator.dev/mcp"
}
```

Agent Plugins uses `"type": "streamable-http"` for the same URL. Tools: `list_projects`, `get_project`, `grep_catalog`, `grep_schema`, `get_schema`.

Do **not** confuse this with the **Flux Operator cluster MCP** ([fluxoperator.dev/mcp-server](https://fluxoperator.dev/mcp-server/)) — that talks to a live cluster. Keep it out of this docs-only plugin.

**Narrative kubernetes.io docs** (not CRD OpenAPI): there is no official Kubernetes project docs MCP. Add GitMCP over [`kubernetes/website`](https://github.com/kubernetes/website) via `/mcp` when a session needs the website, not schemas:

```json
"kubernetes-docs": {
  "type": "http",
  "url": "https://gitmcp.io/kubernetes/website"
}
```

| Option | When to use | Config sketch |
|--------|-------------|----------------|
| **Flux Schema catalog** (wired) | CRD / field / apiVersion lookup for agents | `url: https://schemas.fluxoperator.dev/mcp` |
| **GitMCP remote** (optional add) | kubernetes.io narrative docs | `url: https://gitmcp.io/kubernetes/website` |
| **Docker docs index** | Prefer dedicated FTS search over GitMCP | `docker run -i --rm martoc/mcp-kubernetes-documentation:latest` |
| **`uvx` k8s-docs-mcp** | Want local BM25 + canonical YAML helpers | Pin a version: `uvx k8s-docs-mcp==<version>` |

Do **not** confuse this with cluster API MCPs (`containers/kubernetes-mcp-server`, GKE MCP) — those need kubeconfig/cloud auth and can mutate clusters.

### 7. Terragrunt docs MCP (`terragrunt-docs`, wired)

Official Terragrunt documentation MCP ([docs.terragrunt.com](https://docs.terragrunt.com/)). Read-only: docs, CLI reference, design patterns, changelog, version compatibility, and Gruntwork example repos. **No auth.** Use it for Terragrunt HCL, flags, DAG/stack behavior, and upgrades (`search_docs` → `read_doc_page`; `lookup_reference`; `modernize` on verbatim config). Not a live-cluster or AWS control-plane MCP.

Wired in `.mcp.json` / `mcp.json`:

```json
"terragrunt-docs": {
  "type": "http",
  "url": "https://mcp.docs.terragrunt.com/mcp"
}
```

Agent Plugins uses `"type": "streamable-http"` for the same URL.

### 8. Red Hat Documentation MCP (optional — not in root `mcp.json`)

Official Red Hat docs MCP. Add via `/mcp` when a session needs it. Tools: `redhat_docs_search`, `redhat_docs_fetch`. First use opens Red Hat SSO.

```json
"red-hat-documentation": {
  "type": "streamable-http",
  "url": "https://docs-mcp.api.redhat.com/mcp"
}
```

### 9. SonarQube analysis MCP (in-plugin, GET-only)

Python 3 stdio server using the official **`mcp` SDK** (`MCPServer`, pin `mcp==2.3.0`) for **quality gates, issues, hotspots, measures, and scanner CE tasks**. GET calls go through `sonarclient.py` (allowlist only — not `python-sonarqube-api` / `sonarqube-sdk`, which expose writes). Host URL is taken only from `SONAR_HOST_URL` (no tool-supplied host).

First start of `run.sh` creates `mcp-servers/sonarqube/.venv` and installs `requirements.txt`. Later starts reuse it unless the pin changes.

```json
"sonarqube": {
  "type": "stdio",
  "command": "bash",
  "args": ["mcp-servers/sonarqube/run.sh"]
}
```

Export `SONAR_HOST_URL` and `SONAR_TOKEN` (optional `SONAR_ORGANIZATION` on SonarCloud) where the IDE process can see them. Do **not** commit the token. Use **`/sonar`** (skill `sonar`) for the troubleshooting order.

Official SonarSource MCP (Docker/Java) includes write tools; this plugin does not wire it.

### 10. Load the plugin MCP config

Point your agent host at this package so it picks up `.mcp.json` (Cursor / Claude / Codex) or `mcp.json` (GitHub Copilot). GitHub Copilot in VS Code: [docs/github-copilot-vscode.md](docs/github-copilot-vscode.md). Install a **packaged** Copilot zip, or run `./scripts/package.sh --stage` so `com.github.copilot/` exists in the checkout.

### References

- [hashicorp/terraform-mcp-server](https://github.com/hashicorp/terraform-mcp-server) · [HashiCorp Developer — Terraform MCP](https://developer.hashicorp.com/terraform/mcp-server)
- [AWS Knowledge MCP](https://github.com/awslabs/mcp/tree/main/src/aws-knowledge-mcp-server) · endpoint `https://knowledge-mcp.global.api.aws`
- [Local AWS Documentation MCP](https://github.com/awslabs/mcp/tree/main/src/aws-documentation-mcp-server) (optional `uvx` / Docker)
- [Flux Schema MCP](https://schemas.fluxoperator.dev/agents/) · endpoint `https://schemas.fluxoperator.dev/mcp` · [fluxcd/flux-schema catalog](https://github.com/fluxcd/flux-schema/blob/main/catalog/README.md) · [Flux Schema announcement](https://fluxcd.io/blog/2026/07/flux-schema-validation/)
- [Terragrunt docs MCP](https://docs.terragrunt.com/) · endpoint `https://mcp.docs.terragrunt.com/mcp`
- [GitMCP · kubernetes/website](https://gitmcp.io/kubernetes/website) · [martoc/mcp-kubernetes-documentation](https://github.com/martoc/mcp-kubernetes-documentation) (Docker alt)
- [MCP server for Red Hat Documentation](https://docs.redhat.com/en/documentation/mcp_server_for_red_hat_documentation/current) · endpoint `https://docs-mcp.api.redhat.com/mcp`
- [Microsoft Learn MCP](https://learn.microsoft.com/en-us/training/support/mcp-developer-reference) · endpoint `https://learn.microsoft.com/api/mcp`
- [Google Developer Knowledge MCP](https://developers.google.com/knowledge/mcp) · endpoint `https://developerknowledge.googleapis.com/mcp`
- SonarQube Web API (this plugin: `mcp-servers/sonarqube`, GET allowlist) · [MCP Python SDK](https://py.sdk.modelcontextprotocol.io/) (`mcp==2.3.0`)
- Alignment / slice / TDD / grill / domain / research commands: adapted from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT)
- Intensity ladder, blast-radius, `shortcut:` / closeout: adapted from [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) (MIT)
- Terraform / OpenTofu skill (`skills/terraform/`, no CI/CD templates): adapted from [antonbabenko/terraform-skill](https://github.com/antonbabenko/terraform-skill) (Apache-2.0); HashiCorp style, query/import, test, and Stacks practices aligned with [hashicorp/agent-skills](https://github.com/hashicorp/agent-skills) (MPL-2.0, not vendored) and [Terraform style](https://developer.hashicorp.com/terraform/language/style)
- Python coding standards (`skills/python/`, coding-standards only — not tooling/testing/data-science/web-application): adapted from [ludo-technologies/python-best-practices](https://github.com/ludo-technologies/python-best-practices) (MIT)

## Validate & package

```bash
chmod +x scripts/validate.sh scripts/package.sh hooks/scripts/*.sh skills/*/scripts/*.sh mcp-servers/*/run.sh
./scripts/validate.sh                       # manifests, skills, commands, agents, Copilot + AP layouts
./scripts/package.sh                        # fat zip: dist/devops-cloud-architect.zip
./scripts/package.sh --target ap            # spec-strict: plugin.json + skills/ + mcp.json + mcp-servers/
./scripts/package.sh --target copilot       # portable + generated com.github.copilot/
./scripts/package.sh --target cursor        # Cursor host layout
./scripts/package.sh --target claude        # Claude Code host layout
./scripts/package.sh --target codex         # Codex host layout
./scripts/package.sh --stage                # write com.github.copilot/ into this checkout (gitignored)
```

Release hygiene: `.gitignore` already drops `__pycache__/`, `*.pyc`, `.env`, `.DS_Store`, and generated `com.github.copilot/`.
`package.sh` excludes the same and fails if junk slips into the zip.

## Which command?

| Situation | Path |
|-----------|------|
| Greenfield (no crisp plan) | `/architect` → `/grill` → `/slice` → `/to-spec` → `/to-tickets` → `/implement` |
| Plan exists; ship it | `/implement` (app) · `/python` (`.py` standards) · `/gitops` (layout / Helm / Kustomize / Argo CD) · `/terraform` (HCL) |
| Live incident | `/triage` (not `/debug`) |
| Local app bug | `/debug` |
| Lost in the slash list | `/help` |

## Command boundaries (easy to confuse)

| Pair | Use |
|------|-----|
| `/grill` vs `/grilling` | `/grill` = requirements interview before shaping; `/grilling` = stress-test an existing plan |
| `/debug` vs `/triage` | `/debug` = local/app repro + regression test; `/triage` = stabilize live incident first |
| `/gh-audit` vs `/review-gha` | `/gh-audit` = audit log + run logs; `/review-gha` = workflow YAML rules |
| `/sonar` vs `/mcp` | `/sonar` = quality gate / scanner jobs; `/mcp` = wire connectors |
| `/terraform` vs `/gitops` | `/terraform` = HCL, query/import, Stacks; `/gitops` = Terragrunt, Helm, Kustomize, Argo CD |
| `/terraform` vs `/author-gha` | `/terraform` has no CI templates; pipeline YAML is **gha** |
| `/python` vs `/tdd` | `/python` = coding standards; `/tdd` = red-green-refactor |
| `/debt` | Harvests `shortcut:` markers via **review** (not tdd) |

## Extend

| Add | Where |
|-----|--------|
| Skill | `skills/<name>/SKILL.md` + `agents/openai.yaml` |
| Command | `commands/<name>.md` (Copilot copy is generated at package time) |
| Agent | `agents/<name>.md` (Copilot `.agent.md` is generated at package time) |
| Third-party MCP | `.mcp.json` (Cursor / Claude / Codex) and `mcp.json` (Copilot) |
| Hook | `hooks/scripts/post_tool_hook.py` + `hooks/hooks.json` (Cursor / Codex) and `hooks/claude-hooks.json` (Claude). Copilot hooks JSON is generated. Invokes `python3` (not bash) so native Windows can run it. |

## Skills

| Skill | Commands |
|-------|----------|
| `shape` | `/architect`, `/grill`, `/slice`, `/to-spec`, `/to-tickets` |
| `gitops` | `/gitops`, `/architect`, `/mode`, `/lite`, `/full`, `/ultra` |
| `tdd` | `/implement`, `/tdd`, `/debug` |
| `triage` | `/triage` |
| `mcp` | `/mcp` |
| `review` | `/help`, `/review`, `/audit`, `/debt`, `/mode-help`, `/retro` |
| `gha` | `/author-gha`, `/review-gha` |
| `gh-audit` | `/gh-audit` |
| `research` | `/research` |
| `grilling` | `/grilling` (also used by `/grill`) |
| `domain` | `/domain` |
| `sonar` | `/sonar` |
| `terraform` | `/terraform` |
| `python` | `/python` |
