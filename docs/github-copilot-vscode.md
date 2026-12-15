# GitHub Copilot in VS Code

Copilot loads this repo through its Claude Code layout (see [agent plugin authoring](https://code.visualstudio.com/docs/agents/reference/agent-plugin-reference)): `.claude-plugin/plugin.json`, **skills** in `skills/`, **commands** in `commands/`, **agents** in `agents/`, **hooks** in `hooks/hooks.json`, and **MCP** in `.mcp.json`. There is no Copilot-only copy and no build step.

Use the **Copilot** harness (not **Local**). Local is deprecated and will be removed in February 2027. Prompt files (`.github/prompts/*.prompt.md`) run only on Local.

Official VS Code docs: [Agent plugins](https://code.visualstudio.com/docs/copilot/customization/agent-plugins) · [Custom agents](https://code.visualstudio.com/docs/agent-customization/custom-agents) · [Prompt files (Local only)](https://code.visualstudio.com/docs/agent-customization/prompt-files) · [Migrate to Copilot harness](https://code.visualstudio.com/docs/agent-customization/migrate-customizations)

## 1. Enable plugins

1. Install the **GitHub Copilot** and **GitHub Copilot Chat** extensions.
2. Open Settings and set **`chat.plugins.enabled`** to `true`.
3. In Chat, set the harness to **Copilot** (not Local).

## 2. Install this plugin

Plugins are not VS Code Marketplace extensions. Install the **folder** that contains `.claude-plugin/plugin.json`.

### From the marketplace (updates itself)

This repo ships `.claude-plugin/marketplace.json`, which VS Code and Copilot CLI read.

```json
"chat.plugins.marketplaces": ["ravichandrapatel/devops-cloud-architect"]
```

Then **Customizations → Browse** → install `devops-cloud-architect`. VS Code checks git marketplaces once a day and updates while `extensions.autoUpdate` is on. Releases bump the semver `version` in every manifest (`scripts/bump_version.py`).

Copilot CLI: `copilot plugin marketplace add ravichandrapatel/devops-cloud-architect`, then `copilot plugin install devops-cloud-architect@devops-cloud-architect`. CLI auto-update needs `"autoUpdate": true` on that marketplace's `extraKnownMarketplaces` entry in your user settings.

### From a local folder (this repo)

1. Command Palette → **Chat: Open Customizations** (or Chat title bar → **Open Customizations**).
2. **Plugins** → **+** next to **User** or **Workspace**.
3. Enter the absolute path to this repo. The plugin **name** is `devops-cloud-architect`.
4. Confirm the trust prompt. Review `hooks/` and `.mcp.json` before trusting; they can run local commands and start MCP processes.

Alternatively: Command Palette → **Chat: Install Plugin from Source**.

### Keep a checkout without copying it

For a plugin you are editing in place (WSL/SSH/Dev Container included), add the path on the machine where Copilot runs. Edits apply on the next chat:

```json
"chat.pluginLocations": [
  "/home/ghost/workspace/ai-skills/devops-cloud-architect"
]
```

Remote windows: **Preferences: Open Remote Settings (JSON)**, then the same setting with the **remote** path. Hooks and `terraform-mcp-server` must exist on that remote, not only on the local PC.

### From Git

Same **Install Plugin from Source** flow, with a repo URL. VS Code clones it. After clone, enable the plugin for the Copilot harness (send one chat message if the UI says *Waiting for Session Start*).

### From Copilot CLI (also shows up in VS Code)

```bash
copilot plugin install /path/to/this-plugin-folder
```

VS Code discovers `~/.copilot/installed-plugins/`.

## 3. What actually loads in Copilot

| This package | Copilot VS Code |
|--------------|-----------------|
| `.claude-plugin/plugin.json` | Plugin manifest. Copilot ignores `.cursor-plugin/` and `.codex-plugin/`. |
| `skills/<name>/SKILL.md` | Skills. Shown in **Configure Skills** and as `/<name>`. |
| `commands/*.md` | Slash commands (`/gitops`, `/sonar`, `/mode`, …), loaded as skills. |
| `agents/researcher.md` | Custom agent **researcher**: `Read`/`Grep`/`Glob` map to Copilot's read and search tools, plus the docs MCP servers. No sonarqube. |
| `agents/sonar-triage.md` | Custom agent **sonar-triage**: read/search plus `sonarqube/*`. |
| `hooks/hooks.json` | `SessionStart` injects the intensity ruleset and repo map, `SubagentStart` passes the ruleset to custom agents, `UserPromptSubmit` injects the new level after `/mode` (Copilot CLI 1.0.65+), `PostToolUse` runs GHA checks + `terraform fmt -check`. The scripts see `COPILOT_PLUGIN_ROOT` and answer with Copilot's top-level `additionalContext`. |
| `.mcp.json` | MCP: `terraform`, `aws-knowledge`, `azure-docs`, `gcp-docs`, `flux-schema-catalog`, `terragrunt-docs`, GET-only `sonarqube` (started from `${CLAUDE_PLUGIN_ROOT}`). |

Confirm: Customizations → **Plugins** → `devops-cloud-architect` enabled → open a skill. Start a **new** Copilot chat and type `/` — you should see skill names such as `/gitops`, `/domain`, `/gh-actions`.

`gcp-docs` sends `X-Goog-Api-Key` from `${env:GOOGLE_API_KEY}`. Copilot does not expand that placeholder on remote MCP headers. Set the key in the Copilot/MCP host environment, or paste a real header in your **user** MCP config — do not commit keys.

## 4. Use the skills and slash commands

Skills load as `/<skill-name>`. Copilot also loads `commands/` as skills, so Cursor names such as `/gitops` work in Copilot too.

| You want | Skill | Slash commands (now in Copilot too) |
|----------|--------|-------------------------------------|
| Domain glossary / ADRs | `/domain-model` | `/domain` |
| Decisions / specs / tickets | `/decision-architect` | `/architect` |
| Smallest complete change, levels | `/intensity` | `/mode`, `/lite`, `/full`, `/ultra`, `/implement` |
| IaC / Helm / Kustomize / Argo CD | `/gitops-platform` | `/gitops` |
| Diff review / debt / retro | `/diff-review` | `/help`, `/review`, `/audit`, `/debt`, `/mode-help`, `/retro` |
| Workflow YAML | `/gh-actions` | `/author-gh-actions`, `/review-gh-actions` |
| GitHub audit logs | `/github-audit` | `/gh-audit` |
| Primary-source research | `/primary-research` | `/research` |
| Quality gate / scanner jobs | `/sonar-analysis` | `/sonar` |
| Terraform / OpenTofu HCL | `/terraform-hcl` | `/terraform` (CI YAML is `/author-gh-actions`) |
| Python coding standards | `/python-standards` | `/python` |

Natural language also works if the skill `description` matches, for example: “Review this workflow YAML with the gh-actions skill.”

Boundaries still apply: `/gh-audit` vs `/author-gh-actions`.

## 5. Copilot commands and researcher (this plugin)

After installing the plugin, a new Copilot chat should offer `/architect`, `/gitops`, `/sonar`, **researcher** (docs only), and **sonar-triage** (`sonarqube/*`) in the agent picker.

Edit `commands/<name>.md` or `agents/*.md` directly; every host reads the same files. Keep the agent `tools:` list in Claude Code names so both Claude Code and Copilot resolve it.

**Local harness (deprecated):** `.github/prompts/*.prompt.md` is Local-only and will be removed in February 2027. Use Copilot harness + this plugin.

## 6. MCP in VS Code

After the plugin is enabled, servers from `.mcp.json` appear in the MCP list. Terraform still needs `terraform-mcp-server` on `PATH` (see README). Kubernetes GitMCP and Red Hat docs are not in the default plugin `.mcp.json`.

You can also copy `mcpServers` from `.mcp.json` into user/workspace MCP settings if you are not installing the plugin (replace `${CLAUDE_PLUGIN_ROOT}` with the checkout path). `sonarqube` is the GET-only analysis server under `mcp-servers/sonarqube/`; do not add another in-plugin MCP. Set `SONAR_HOST_URL` / `SONAR_TOKEN` in the Copilot host env — do not commit tokens.

## 7. Verify

1. Plugins page: `devops-cloud-architect` listed and enabled for Copilot + this workspace.
2. **Chat: Configure Skills** lists `decision-architect`, `domain-model`, `gh-actions`, `gitops-platform`, `intensity`, `python-standards`, `sonar-analysis`, `terraform-hcl`, … (11 skills).
3. New Copilot chat: `/architect`, `/gitops`, and `/domain` appear under `/`. **researcher** and **sonar-triage** are in the agent picker.
4. MCP list shows `terraform`, `aws-knowledge`, `azure-docs`, `gcp-docs`, `flux-schema-catalog`, `terragrunt-docs`, `sonarqube` (not Kubernetes GitMCP / Red Hat unless added). `gcp-docs` only if the API key is a real header/env Copilot will send.
5. Edit a workflow YAML (or a `.tf` file) and confirm the post-tool hook can run (`python3 hooks/scripts/post_tool_hook.py`).
6. A new chat starts with `INTENSITY ACTIVE — level: full` in context (`python3 hooks/scripts/intensity.py --self-check` runs the hook tests locally).

If the plugin is missing: `chat.plugins.enabled`, Copilot harness, `.claude-plugin/plugin.json` `name` is kebab-case `devops-cloud-architect`, and you installed the **plugin root** (not `skills/` alone).

## 8. Enable / disable / uninstall

Customizations → **Plugins**. Workspace enablement writes `enabledPlugins` in `.github/copilot/settings.json` of the chat working directory — review before commit. Policy-managed plugins cannot be toggled. Uninstall from the plugin details page.
