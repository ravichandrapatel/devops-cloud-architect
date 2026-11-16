# github-actions-skill

**Agent-agnostic** package to **write and review** secure GitHub Actions workflows and composite actions.

**Repository:** https://github.com/ravichandrapatel/github-actions-skill  
**Single rule list:** [`skills/github-actions/rules-catalog.md`](skills/github-actions/rules-catalog.md)

## Layout

```text
github-actions-skill/
├── AGENTS.md                 # Thin pointer → skill + catalog
├── INSTALL.md                # Per-agent copy instructions
├── LICENSE
├── README.md
├── plugin.json               # Agent Plugins 1.0 manifest
├── .cursor-plugin/           # Cursor plugin metadata
├── .claude-plugin/           # Claude Code plugin metadata
├── .codex-plugin/            # Codex plugin metadata
├── agents/                   # Host agent prompts (thin)
├── commands/                 # Host slash/command prompts (thin)
├── hooks/
│   ├── check_gha.py          # Policy checker (GHA_RULE_*)
│   ├── hooks.json            # Cursor post-edit hooks
│   └── test_check_gha.py     # Unit tests
└── skills/
    └── github-actions/
        ├── SKILL.md          # Authoring workflow + skeletons
        ├── rules-catalog.md  # Canonical rules (only full checklist)
        └── examples.md       # Good/bad YAML per rule ID
```

## Quick start

```bash
git clone https://github.com/ravichandrapatel/github-actions-skill.git
cd github-actions-skill
python3 -m pip install pyyaml

# Copy skill / AGENTS / checker for your host — see INSTALL.md
python3 hooks/check_gha.py path/to/workflow.yml
```

**Per-agent copy steps:** [INSTALL.md](INSTALL.md).

## Checker

```bash
python3 hooks/check_gha.py path/to/workflow.yml
cd hooks && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest test_check_gha
```

```text
path/workflow.yml:15:16: error[GHA_RULE_14] jobs.main.steps[1].run: ...
    |
 15 |           echo "${{ inputs.message }}"
    |                ^
```

Exit codes: `0` clean · `1` violations · `2` usage / I/O error.

## Design

- **One rule catalog** — agents/commands/AGENTS point at it; no parallel checklists.
- **Copy what your agent needs** — documented in INSTALL.md.
- **Write first, validate always** — skill + catalog; `check_gha.py` enforces the IDs.

## License

MIT — see [LICENSE](LICENSE).
