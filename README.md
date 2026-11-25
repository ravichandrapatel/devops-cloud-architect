# devops-cloud-architect

Portable **Agent Plugins**-style package: root manifest + functional folders for
skills, commands, agents, hooks, and MCP.

## Layout

```text
devops-cloud-architect/
├── plugin.json                 # Agent Plugins 1.0 (portable)
├── .cursor-plugin/plugin.json  # Cursor
├── .claude-plugin/plugin.json  # Claude Code / Cowork
├── .codex-plugin/plugin.json   # Codex compatibility
├── com.github.copilot/         # Copilot hooks only (no copied commands)
├── docs/github-copilot-vscode.md
├── .mcp.json                   # Third-party MCP / connectors (Cursor / Claude / Codex)
├── mcp.json                    # Same servers, Agent Plugins 1.0 (Copilot)
├── LICENSE
├── skills/<name>/
│   ├── SKILL.md
│   ├── agents/openai.yaml      # ChatGPT / Codex UI metadata
│   ├── scripts/
│   └── references/
├── commands/                   # slash commands (root)
├── agents/                     # host subagents (researcher.md)
├── hooks/
│   ├── hooks.json              # Cursor / Codex postToolUse
│   ├── claude-hooks.json       # Claude Code PostToolUse
│   └── scripts/check-gha-hook.sh
└── scripts/validate.sh
```

Functional folders stay at the **plugin root** (not nested under manifest dirs).
No in-plugin MCP server — wire third-party connectors in `.mcp.json`.

## MCP installation

[`.mcp.json`](.mcp.json) wires **docs-only** third-party MCP servers (no cloud mutation / resource-control tools).

| Server key | Purpose | Runtime |
|------------|---------|---------|
| `terraform` | HashiCorp Terraform registry docs | Go binary `terraform-mcp-server` |
| `aws-knowledge` | Official AWS docs / knowledge | HTTPS — no creds |
| `azure-docs` | Official Microsoft Learn / Azure docs | HTTPS — no creds |
| `gcp-docs` | Official Google Developer Knowledge (incl. docs.cloud.google.com) | HTTPS — `GOOGLE_API_KEY` |
| `kubernetes-docs` | kubernetes.io website docs (GitMCP over `kubernetes/website`) | HTTPS — no creds |
| `red-hat-documentation` | Official Red Hat product docs | HTTPS — Red Hat SSO on first use |

### Prerequisites

- [Go](https://go.dev/dl/) (Terraform MCP only)
- Outbound HTTPS to the remote MCP hosts below
- Host must support **remote/HTTP** MCP (Cursor and most current agents do)
- `GOOGLE_API_KEY` in the agent host environment for `gcp-docs` (see `.env.example`)
- Red Hat account (SSO) for `red-hat-documentation` on first tool use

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

### 6. Kubernetes docs MCP (remote — preferred, no `uvx`)

There is **no official Kubernetes project docs MCP**. Default here is a remote GitMCP over the official [`kubernetes/website`](https://github.com/kubernetes/website) repo (same source as kubernetes.io):

```json
"kubernetes-docs": {
  "type": "http",
  "url": "https://gitmcp.io/kubernetes/website"
}
```

| Option | When to use | Config sketch |
|--------|-------------|----------------|
| **GitMCP remote** (default here) | No install; host supports HTTP MCP | `url: https://gitmcp.io/kubernetes/website` |
| **Docker docs index** | Prefer dedicated FTS search over GitMCP | `docker run -i --rm martoc/mcp-kubernetes-documentation:latest` |
| **`uvx` k8s-docs-mcp** | Want local BM25 + canonical YAML helpers | Pin a version: `uvx k8s-docs-mcp==<version>` |

Do **not** confuse this with cluster API MCPs (`containers/kubernetes-mcp-server`, GKE MCP) — those need kubeconfig/cloud auth and can mutate clusters.

### 7. Red Hat Documentation MCP (official remote)

Official Red Hat docs MCP. Tools: `redhat_docs_search`, `redhat_docs_fetch`. First use opens Red Hat SSO; session refreshes afterward.

```json
"red-hat-documentation": {
  "type": "streamable-http",
  "url": "https://docs-mcp.api.redhat.com/mcp"
}
```

### 8. Load the plugin MCP config

Point your agent host at this package so it picks up `.mcp.json` (Cursor / Claude / Codex) or `mcp.json` (GitHub Copilot). GitHub Copilot in VS Code: [docs/github-copilot-vscode.md](docs/github-copilot-vscode.md) — skills load from `skills/`; do not copy `commands/` into `com.github.copilot/`.

### References

- [hashicorp/terraform-mcp-server](https://github.com/hashicorp/terraform-mcp-server) · [HashiCorp Developer — Terraform MCP](https://developer.hashicorp.com/terraform/mcp-server)
- [AWS Knowledge MCP](https://github.com/awslabs/mcp/tree/main/src/aws-knowledge-mcp-server) · endpoint `https://knowledge-mcp.global.api.aws`
- [Local AWS Documentation MCP](https://github.com/awslabs/mcp/tree/main/src/aws-documentation-mcp-server) (optional `uvx` / Docker)
- [GitMCP · kubernetes/website](https://gitmcp.io/kubernetes/website) · [martoc/mcp-kubernetes-documentation](https://github.com/martoc/mcp-kubernetes-documentation) (Docker alt)
- [MCP server for Red Hat Documentation](https://docs.redhat.com/en/documentation/mcp_server_for_red_hat_documentation/current) · endpoint `https://docs-mcp.api.redhat.com/mcp`
- [Microsoft Learn MCP](https://learn.microsoft.com/en-us/training/support/mcp-developer-reference) · endpoint `https://learn.microsoft.com/api/mcp`
- [Google Developer Knowledge MCP](https://developers.google.com/knowledge/mcp) · endpoint `https://developerknowledge.googleapis.com/mcp`

## Validate & package

```bash
chmod +x scripts/validate.sh scripts/package.sh hooks/scripts/*.sh skills/*/scripts/*.sh
./scripts/validate.sh          # manifests, skills, commands, agents, GHA self-check
./scripts/package.sh           # runs validate, writes dist/devops-cloud-architect.zip
```

Release hygiene: `.gitignore` already drops `__pycache__/`, `*.pyc`, `.env`, `.DS_Store`.
`package.sh` excludes the same and fails if junk slips into the zip.

## Command boundaries (easy to confuse)

| Pair | Use |
|------|-----|
| `/grill` vs `/grilling` | `/grill` = requirements interview before shaping; `/grilling` = stress-test an existing plan |
| `/debug` vs `/triage` | `/debug` = local/app repro + regression test; `/triage` = stabilize live incident first |
| `/gh-audit` vs `/review-gha` | `/gh-audit` = audit log + run logs; `/review-gha` = workflow YAML rules |
| `/debt` | Harvests `shortcut:` markers via **review** (not tdd) |

## Extend

| Add | Where |
|-----|--------|
| Skill | `skills/<name>/SKILL.md` + `agents/openai.yaml` |
| Command | `commands/<name>.md` (Cursor / Claude / Codex). Copilot: invoke the **skill** name; see [docs/github-copilot-vscode.md](docs/github-copilot-vscode.md) |
| Third-party MCP | `.mcp.json` (Cursor / Claude / Codex) and `mcp.json` (Copilot) |
| Hook | `hooks/scripts/` + host hook JSON (`hooks/hooks.json`, `hooks/claude-hooks.json`, `com.github.copilot/hooks/hooks.json`) |

## Skills

| Skill | Commands |
|-------|----------|
| `shape` | `/architect`, `/grill`, `/slice`, `/to-spec`, `/to-tickets` |
| `iac` | `/iac`, `/architect`, `/mode`, `/lite`, `/full`, `/ultra` |
| `tdd` | `/implement`, `/tdd`, `/debug` |
| `triage` | `/triage` |
| `mcp` | `/mcp` |
| `review` | `/review`, `/audit`, `/debt`, `/mode-help`, `/retro` |
| `gha` | `/author-gha`, `/review-gha` |
| `gh-audit` | `/gh-audit` |
| `research` | `/research` |
| `grilling` | `/grilling` (also used by `/grill`) |
| `domain` | `/domain` |
