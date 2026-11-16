# Installation

Clone this repository from GitHub, then **copy** (or symlink) the pieces your agent needs.

**Rules live only in** `skills/github-actions/rules-catalog.md`. Other files point at that catalog—do not invent a second checklist.

```bash
git clone https://github.com/ravichandrapatel/github-actions-skill.git
export PLUGIN="$PWD/github-actions-skill"   # absolute path to this repo
python3 -m pip install --user pyyaml        # for hooks/check_gha.py
```

`$REPO` is your project root. Prefer `cp -a` when committing into `$REPO`; use `ln -sfn` for a live link to the clone.

---

## Checker only (any CI / pre-commit)

```bash
mkdir -p "$REPO/scripts"
cp "$PLUGIN/hooks/check_gha.py" "$REPO/scripts/check_gha.py"
chmod +x "$REPO/scripts/check_gha.py"
python3 "$REPO/scripts/check_gha.py" path/to/workflow.yml
```

Or call: `python3 "$PLUGIN/hooks/check_gha.py" …`.

---

## Universal (any coding agent)

```bash
mkdir -p "$REPO/.agents/skills" "$REPO/scripts"
cp -a "$PLUGIN/skills/github-actions" "$REPO/.agents/skills/github-actions"
# or: ln -sfn "$PLUGIN/skills/github-actions" "$REPO/.agents/skills/github-actions"

cp "$PLUGIN/AGENTS.md" "$REPO/AGENTS.md"
cp "$PLUGIN/hooks/check_gha.py" "$REPO/scripts/check_gha.py"
```

---

## Cursor

**Option A — local plugin**

```bash
mkdir -p ~/.cursor/plugins/local
ln -sfn "$PLUGIN" ~/.cursor/plugins/local/github-actions
```

Enable **github-actions** in Cursor → Settings → Plugins, then reload.

**Option B — project copies**

```bash
mkdir -p "$REPO/.cursor/skills" "$REPO/scripts"

cp -a "$PLUGIN/skills/github-actions" "$REPO/.cursor/skills/github-actions"
cp "$PLUGIN/AGENTS.md" "$REPO/AGENTS.md"
cp "$PLUGIN/hooks/check_gha.py" "$REPO/scripts/check_gha.py"

cat > "$REPO/.cursor/hooks.json" <<EOF
{
  "version": 1,
  "hooks": {
    "afterFileEdit": [
      { "command": "python3 $REPO/scripts/check_gha.py", "timeout": 20 }
    ],
    "postToolUse": [
      {
        "command": "python3 $REPO/scripts/check_gha.py",
        "matcher": "Write|StrReplace",
        "timeout": 20
      }
    ]
  }
}
EOF
```

Optional: copy `agents/` and `commands/` if your Cursor build loads them from the project (Option A loads them via the plugin symlink).

---

## Claude Code

```bash
mkdir -p ~/.claude/skills
cp -a "$PLUGIN/skills/github-actions" ~/.claude/skills/github-actions
# or: ln -sfn "$PLUGIN/skills/github-actions" ~/.claude/skills/github-actions

mkdir -p "$REPO/.claude/skills" "$REPO/scripts"
cp -a "$PLUGIN/skills/github-actions" "$REPO/.claude/skills/github-actions"
cp "$PLUGIN/AGENTS.md" "$REPO/.claude/AGENTS.md"
cp "$PLUGIN/AGENTS.md" "$REPO/AGENTS.md"
cp "$PLUGIN/hooks/check_gha.py" "$REPO/scripts/check_gha.py"
```

---

## OpenAI Codex

```bash
mkdir -p ~/.codex/skills
cp -a "$PLUGIN/skills/github-actions" ~/.codex/skills/github-actions

mkdir -p "$REPO/.agents/skills" "$REPO/scripts"
cp -a "$PLUGIN/skills/github-actions" "$REPO/.agents/skills/github-actions"
cp "$PLUGIN/AGENTS.md" "$REPO/AGENTS.md"
cp "$PLUGIN/hooks/check_gha.py" "$REPO/scripts/check_gha.py"
```

---

## GitHub Copilot (VS Code + Copilot CLI)

### Skill + instructions

```bash
mkdir -p "$REPO/.github/skills" "$REPO/.github/instructions" "$REPO/scripts" "$REPO/.vscode"

cp -a "$PLUGIN/skills/github-actions" "$REPO/.github/skills/github-actions"
cp "$PLUGIN/AGENTS.md" "$REPO/AGENTS.md"
cp "$PLUGIN/hooks/check_gha.py" "$REPO/scripts/check_gha.py"

cat > "$REPO/.github/instructions/github-actions.instructions.md" <<'EOF'
---
name: GitHub Actions secure authoring
description: Write and review GitHub Actions YAML using the github-actions skill and rules-catalog.
applyTo: "**/.github/workflows/**,**/.github/actions/**,**/action.y*ml,**/workflows/**/*.y*ml"
---

Load the `github-actions` skill. Apply every rule in
`.github/skills/github-actions/rules-catalog.md` only.
Validate with `python3 scripts/check_gha.py`, then actionlint / Bandit / ShellCheck as listed in that catalog.
EOF

cp "$PLUGIN/AGENTS.md" "$REPO/.github/copilot-instructions.md"
```

Merge into `$REPO/.vscode/settings.json`:

```json
{
  "github.copilot.chat.codeGeneration.useInstructionFiles": true,
  "chat.includeApplyingInstructions": true,
  "chat.useAgentsMdFile": true
}
```

### Copilot CLI — personal skill

```bash
mkdir -p ~/.copilot/skills
cp -a "$PLUGIN/skills/github-actions" ~/.copilot/skills/github-actions
```

### Copilot CLI — Agent Plugins package

```bash
copilot plugin install "$PLUGIN"
# or:
# copilot plugin install ravichandrapatel/github-actions-skill

copilot plugin list
```

Re-run `copilot plugin install` after pulling updates (CLI caches plugins).

---

## Windsurf / Continue / Aider / other

```bash
mkdir -p "$REPO/vendor" "$REPO/scripts"
cp -a "$PLUGIN/skills/github-actions" "$REPO/vendor/github-actions-skill"
cp "$PLUGIN/AGENTS.md" "$REPO/AGENTS.md"
cp "$PLUGIN/hooks/check_gha.py" "$REPO/scripts/check_gha.py"
```

---

## What to copy (cheat sheet)

| Piece | Path in this repo | Typical destination |
|-------|-------------------|---------------------|
| Skill | `skills/github-actions/` | `.agents/skills/`, `.cursor/skills/`, `.claude/skills/`, `.codex/skills/`, `.github/skills/`, `~/.copilot/skills/` |
| Catalog | `skills/github-actions/rules-catalog.md` | Travels with the skill directory |
| Pointer | `AGENTS.md` | Repo root and/or `.claude/AGENTS.md` |
| Agents / commands | `agents/`, `commands/` | Via Cursor plugin symlink, or copy if the host loads them |
| Checker | `hooks/check_gha.py` | `$REPO/scripts/check_gha.py` or CI |

---

## Verify

```bash
python3 "$PLUGIN/hooks/check_gha.py" path/to/workflow.yml
cd "$PLUGIN/hooks" && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest test_check_gha
```

Ask the agent to use the `github-actions` skill, apply `rules-catalog.md`, and fix every `GHA_RULE_*` finding.

---

## Uninstall

Remove the copies/symlinks you added.  
Cursor plugin: `rm ~/.cursor/plugins/local/github-actions`.  
Copilot plugin: `copilot plugin uninstall github-actions`.

---

## License

MIT — see [LICENSE](LICENSE).
