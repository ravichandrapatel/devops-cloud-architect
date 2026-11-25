# GitHub Copilot in VS Code

This plugin does **not** copy slash commands or agents into `com.github.copilot/`. Copilot’s Agent Plugins 1.0 layout loads **skills** from `skills/` and **MCP** from `mcp.json`. Cursor/Claude/Codex slash files stay in root `commands/`; the researcher stays in `agents/researcher.md`.

Use the **Copilot** harness (not **Local**). Local is deprecated and will be removed in February 2027. Prompt files (`.github/prompts/*.prompt.md`) run only on Local.

Official VS Code docs: [Agent plugins](https://code.visualstudio.com/docs/copilot/customization/agent-plugins) · [Custom agents](https://code.visualstudio.com/docs/agent-customization/custom-agents) · [Prompt files (Local only)](https://code.visualstudio.com/docs/agent-customization/prompt-files) · [Migrate to Copilot harness](https://code.visualstudio.com/docs/agent-customization/migrate-customizations)

## 1. Enable plugins

1. Install the **GitHub Copilot** and **GitHub Copilot Chat** extensions.
2. Open Settings and set **`chat.plugins.enabled`** to `true`.
3. In Chat, set the harness to **Copilot** (not Local).

## 2. Install this plugin

Plugins are not VS Code Marketplace extensions. Install the **folder** that contains `plugin.json`.

### From a local folder (this repo)

1. Command Palette → **Chat: Open Customizations** (or Chat title bar → **Open Customizations**).
2. **Plugins** → **+** next to **User** or **Workspace**.
3. Enter the absolute path to this plugin folder (the directory that contains `plugin.json`). The plugin **name** is `devops-cloud-architect`.
4. Confirm the trust prompt. Review `hooks/` and `mcp.json` before trusting; they can run local commands and start MCP processes.

Alternatively: Command Palette → **Chat: Install Plugin from Source**.

### Keep a checkout without copying it

For a plugin you are editing in place (WSL/SSH/Dev Container included), add the path on the machine where Copilot runs:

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
| `skills/<name>/SKILL.md` | Skills. Shown in **Configure Skills** and as `/<name>` (skill **name**, not Cursor command name). |
| `mcp.json` | Docs-only MCP servers (`terraform`, `aws-knowledge`, `azure-docs`, `gcp-docs`, `kubernetes-docs`, `red-hat-documentation`). |
| `com.github.copilot/hooks/hooks.json` | Post-tool GHA lint (`hooks/scripts/check-gha-hook.sh`). |
| `commands/*.md` | **Not loaded.** Cursor/Claude/Codex only. |
| `agents/researcher.md` | **Not loaded.** Copilot custom agents are `.github/agents/*.agent.md` or `com.github.copilot/agents/`. |
| `.mcp.json` | **Not loaded** by Copilot. Cursor/Claude/Codex. Same servers as `mcp.json`. |

Confirm: Customizations → **Plugins** → `devops-cloud-architect` enabled → open a skill. Start a **new** Copilot chat and type `/` — you should see skill names such as `/iac`, `/domain`, `/gha`.

`gcp-docs` sends `X-Goog-Api-Key` from `${env:GOOGLE_API_KEY}`. Copilot does not expand that placeholder on remote MCP headers. Set the key in the Copilot/MCP host environment, or paste a real header in your **user** MCP config — do not commit keys.

## 4. Use the skills (no command copies)

Each Cursor slash command is a thin “load this skill” wrapper. In Copilot, invoke the **skill**:

| You want | Copilot (skill `/name`) | Cursor command (not in Copilot) |
|----------|-------------------------|----------------------------------|
| Domain glossary / ADRs | `/domain` | `/domain` |
| Shape / decision mapping | `/shape` | `/architect`, `/grill`, `/slice`, `/to-spec`, `/to-tickets` |
| IaC / intensity | `/iac` | `/iac`, `/architect`, `/mode`, `/lite`, `/full`, `/ultra` |
| App TDD / debug | `/tdd` | `/implement`, `/tdd`, `/debug` |
| Incident triage | `/triage` | `/triage` |
| Wire docs MCP | `/mcp` | `/mcp` |
| Diff review / debt / retro | `/review` | `/review`, `/audit`, `/debt`, `/mode-help`, `/retro` |
| Workflow YAML | `/gha` | `/author-gha`, `/review-gha` |
| GitHub audit logs | `/gh-audit` | `/gh-audit` |
| Primary-source research | `/research` | `/research` |
| Stress-test a plan | `/grilling` | `/grilling` |

Natural language also works if the skill `description` matches, for example: “Triage this cluster outage using the triage skill.”

Boundaries still apply: `/grill` (shape) vs `/grilling`; `/debug` (tdd) vs `/triage`; `/gh-audit` vs `/gha`.

## 5. Optional: Copilot-only aliases in **your** repo

Do not add these under this plugin. Put them in the **consumer** workspace if you need extra `/` names.

### Custom agent (researcher)

Copilot harness reads `.github/agents/` (`.agent.md` or `.md`).

```bash
mkdir -p .github/agents
cp /path/to/this-plugin/agents/researcher.md \
   .github/agents/researcher.agent.md
```

Frontmatter Copilot understands: `name`, `description`, `tools`. Example read-only set:

```yaml
---
name: researcher
description: Read-only primary-source research for docs, specs, and repo conventions.
tools: ['read', 'search']
---
```

Keep the body from `agents/researcher.md`. Command Palette → **Chat: New Custom Agent** if you prefer the editor. Then pick the agent in Chat.

### Slash aliases (`/architect`, `/implement`, …)

**Copilot harness does not run `.github/prompts/*.prompt.md`.** Those are Local-only. For Copilot, either:

1. Use the skill names in the table above, or
2. Add a **workspace skill** that is only an alias (same idea as `commands/architect.md`):

```markdown
---
name: architect
description: Shape cloud/platform decisions before IaC or manifests.
---

Load the **shape** and **iac** skills from the devops-cloud-architect plugin.
Follow skills/shape and skills/iac. End with iac risk closeout.
```

Save as `.github/skills/architect/SKILL.md` (folder name = `name`). Repeat only for aliases you actually type.

**Local harness (deprecated):** copy a command to `.github/prompts/architect.prompt.md` and invoke `/architect` there. Convert to a skill before Local goes away.

### Plugin-shipped Copilot commands (this package, if you must)

Copilot Agent Plugins 1.0 looks for `com.github.copilot/commands/`. This repo **on purpose** does not ship that tree. To add one command as a plugin author:

```bash
mkdir -p com.github.copilot/commands
cp commands/architect.md com.github.copilot/commands/architect.md
```

Reinstall or **Chat: Update Plugins**, then check `/architect` in a new Copilot session. Prefer workspace skills over duplicating all 26 files here.

## 6. MCP in VS Code

After the plugin is enabled, servers from `mcp.json` appear in the MCP list. Terraform still needs `terraform-mcp-server` on `PATH` (see README). Red Hat docs MCP uses SSO on first tool call.

You can also copy `mcpServers` from `mcp.json` into user/workspace MCP settings if you are not installing the plugin. Do not add an in-plugin MCP **server** (no `src/` MCP process in this package).

## 7. Verify

1. Plugins page: `devops-cloud-architect` listed and enabled for Copilot + this workspace.
2. **Chat: Configure Skills** lists `domain`, `gha`, `iac`, … (11 skills).
3. New Copilot chat: `/iac` or `/domain` appears under `/`.
4. MCP list shows the six docs servers; `gcp-docs` only if the API key is a real header/env Copilot will send.
5. Edit a workflow YAML and confirm the GHA hook script can run (`python3`, `skills/gha/scripts/check_gha.py`).

If the plugin is missing: `chat.plugins.enabled`, Copilot harness, `plugin.json` `name` is kebab-case `devops-cloud-architect`, and you installed the **plugin root** (not `skills/` alone).

## 8. Enable / disable / uninstall

Customizations → **Plugins**. Workspace enablement writes `enabledPlugins` in `.github/copilot/settings.json` of the chat working directory — review before commit. Policy-managed plugins cannot be toggled. Uninstall from the plugin details page.
