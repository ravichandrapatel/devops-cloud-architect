# DevOps & Cloud MCP Server Selection, Security & Authoring

This plugin wires MCP via root `.mcp.json`: third-party docs remotes, plus one
in-plugin stdio server (`sonarqube` — GET-only quality gates / scanner jobs).

Use this reference with `/mcp` when connecting AI coding agents to infrastructure tools. Extra custom servers belong in a **consumer** repo. For SonarQube analysis troubleshooting use **`/sonar`**.

## 1. Selection Ladder: Prefer Official & Read-Only First

Before writing a custom MCP server, check existing official or vetted servers in strict order:

1. **Documentation & Schema Grounding (Zero state risk):**
  - **AWS Knowledge MCP (remote):** Managed docs/knowledge at `https://knowledge-mcp.global.api.aws` (wired as `aws-knowledge` in `.mcp.json`). No AWS credentials, no `uvx`. Prefer this when the host supports HTTP MCP.
  - **Local AWS Documentation MCP (optional):** `uvx awslabs.aws-documentation-mcp-server@1.2.7` or Docker — only if remote HTTP MCP is unavailable.
  - **Microsoft Learn MCP (remote):** `https://learn.microsoft.com/api/mcp` (wired as `azure-docs`). Unauthenticated Azure/Microsoft docs. Not Azure resource MCP.
  - **Google Developer Knowledge MCP (remote):** `https://developerknowledge.googleapis.com/mcp` (wired as `gcp-docs`). Needs `GOOGLE_API_KEY` via `X-Goog-Api-Key`. Covers docs.cloud.google.com. Not Compute/GKE product MCPs.
  - **HashiCorp Terraform MCP:** Go binary `terraform-mcp-server` (wired as `terraform` with `--toolsets registry`). No TFE token for public registry docs.
  - **Kubernetes docs (remote):** `https://gitmcp.io/kubernetes/website` (wired as `kubernetes-docs`). No official k8s.io docs MCP; this GitMCP targets `kubernetes/website`. Docker alt: `martoc/mcp-kubernetes-documentation`. Not a cluster API MCP.
  - **Red Hat Documentation MCP (official remote):** `https://docs-mcp.api.redhat.com/mcp` (wired as `red-hat-documentation`, `streamable-http`). Red Hat SSO on first use; tools `redhat_docs_search` / `redhat_docs_fetch`.
  - See README **MCP installation**. Prefer official MCP servers over scraping docs by hand.
2. **Cloud Provider Control Planes (Scoped Read-Only Identity):**
   - **AWS API / Service MCP Servers (`awslabs/mcp`):** Run with `READ_OPERATIONS_ONLY` enabled and a dedicated read-only IAM role.
   - **Google Cloud Managed MCP Endpoints:** Enable product-level remote MCP endpoints governed by Google Cloud IAM RBAC.
   - **Azure MCP Server (v2.0+):** Authenticate via Entra ID with read-only RBAC roles for diagnostics, AKS, and cost queries.
3. **Cluster, CI/CD & Observability Inspection:**
   - **Kubernetes (`kubectl-mcp-server` / `mcp-server-kubernetes`):** Bind a read-only `ClusterRole` (`get`, `list`, `watch`, `pods/log`) for safe cluster diagnostics.
   - **GitHub / CI/CD & Telemetry MCPs (GitHub, Grafana, Datadog, OpenTelemetry/OpenObserve):** Query workflow runs, logs, metrics, and traces during triage without granting mutation permissions.

## 2. Security & Blast-Radius Guardrails for DevOps MCP

Apply minimalism and fail-closed security to every MCP configuration:

- **Default to read-only:** Strip write/delete tools or enforce read-only flags in local IDE configs (`.vscode/mcp.json`, `.cursor/mcp.json`, CLI config). Infrastructure mutations belong in version-controlled GitOps PRs, not ad-hoc agent tool calls.
- **Isolate credentials:** Never pass root/admin profiles to an MCP server. Use short-lived STS/OIDC sessions or scoped service accounts limited to non-production or read-only views.
- **Audit context bloat:** Enable only the 2 to 4 MCP servers needed for the active task; loading dozens of tool schemas degrades tool selection accuracy and burns context tokens.
- **Follow modern MCP auth standards:** For remote HTTP MCP servers, use stateless Streamable HTTP transport with explicit resource handles and OAuth / Client ID Metadata Documents (CIMD) validation rather than static shared tokens.

## 3. Building Custom DevOps MCP Servers (FastMCP Pattern)

Build a custom Python (`FastMCP`) or TypeScript MCP server **in the consuming application repo** only when no official server exposes internal platform APIs, runbooks, or CLI wrappers. Do not add another under this plugin (`mcp-servers/sonarqube` is the analysis exception):

1. **Design narrow, deterministic tools:**
   - Expose domain actions (`get_cell_health`, `validate_kyverno_policy`, `search_internal_docs`) rather than an unrestricted `run_bash` tool.
   - Validate all inputs with strict Pydantic/JSON schemas and allowlists before invoking subprocesses (`gh`, `kubectl`, `terragrunt`).
2. **Return concise, structured outputs:**
   - Filter and truncate verbose CLI JSON output inside the MCP tool so the model receives high-signal fields instead of 50 KB of raw metadata.
3. **Include runnable verification:**
   - Test tool schemas and edge cases with unit tests and the MCP Inspector (`npx @modelcontextprotocol/inspector@2.16.0`) before wiring into IDE agent configs.
