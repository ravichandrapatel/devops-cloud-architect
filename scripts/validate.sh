#!/usr/bin/env bash
# Plugin checks: manifests, versions, skills, commands, agents, hooks, links, no cache junk.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
fail=0

check_json() {
  if python3 -c "import json,sys; json.load(open(sys.argv[1], encoding='utf-8'))" "$1" 2>/dev/null; then
    echo "OK: $1"
  else
    echo "FAIL: $1" >&2
    fail=1
  fi
}

path_exists() {
  local manifest="$1"
  shift
  local rel
  rel="$(python3 - "$manifest" "$@" <<'PY'
import json, sys
cur = json.load(open(sys.argv[1], encoding="utf-8"))
for part in sys.argv[2:]:
    cur = cur.get(part) if isinstance(cur, dict) else None
print(cur if isinstance(cur, str) else "")
PY
)"
  local label="$*"
  [[ -z "$rel" ]] && return 0
  if [[ -e "$ROOT/${rel#./}" ]]; then
    echo "OK: $manifest $label -> $rel"
  else
    echo "FAIL: $manifest $label -> missing $rel" >&2
    fail=1
  fi
}

echo "Validating devops-cloud-architect..."
for sh in scripts/*.sh hooks/scripts/*.sh skills/*/scripts/*.sh mcp-servers/*/run.sh; do
  [[ -f "$sh" ]] || continue
  [[ -x "$sh" ]] || chmod +x "$sh"
done
for f in .cursor-plugin/plugin.json .claude-plugin/plugin.json \
         .codex-plugin/plugin.json .mcp.json hooks/cursor-hooks.json \
         hooks/hooks.json .claude-plugin/marketplace.json; do
  [[ -f "$f" ]] || { echo "FAIL: missing $f" >&2; fail=1; continue; }
  check_json "$f"
done

# One marketplace file serves Claude Code, VS Code / Copilot CLI, and Codex (fallback path).
if python3 - "$ROOT" <<'PY'
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
load = lambda rel: json.loads((root / rel).read_text(encoding="utf-8"))
market = load(".claude-plugin/marketplace.json")
names = {rel: load(rel)["name"] for rel in (
    ".claude-plugin/plugin.json", ".cursor-plugin/plugin.json", ".codex-plugin/plugin.json")}
plugin = names[".claude-plugin/plugin.json"]
bad = []
if not market.get("owner", {}).get("name"):
    bad.append("marketplace owner.name is required")
entries = market.get("plugins", [])
if [e.get("name") for e in entries] != [plugin]:
    bad.append(f"marketplace plugins must be exactly [{plugin}]")
if entries and entries[0].get("source") != "./":
    bad.append("marketplace plugin source must be ./ (plugin lives at the repo root)")
if len(set(names.values())) != 1:
    bad.append(f"plugin names differ: {names}")
for b in bad:
    print(f"FAIL: {b}", file=sys.stderr)
sys.exit(1 if bad else 0)
PY
then
  echo "OK: .claude-plugin/marketplace.json matches plugin names"
else
  fail=1
fi

python3 -B scripts/bump_version.py --check || fail=1

path_exists .cursor-plugin/plugin.json skills
path_exists .cursor-plugin/plugin.json commands
path_exists .cursor-plugin/plugin.json agents
path_exists .cursor-plugin/plugin.json hooks
path_exists .cursor-plugin/plugin.json mcpServers
path_exists .claude-plugin/plugin.json skills
path_exists .claude-plugin/plugin.json commands
path_exists .claude-plugin/plugin.json agents
path_exists .claude-plugin/plugin.json hooks
path_exists .claude-plugin/plugin.json mcpServers
path_exists .codex-plugin/plugin.json skills
path_exists .codex-plugin/plugin.json commands
path_exists .codex-plugin/plugin.json agents
path_exists .codex-plugin/plugin.json mcpServers
path_exists .codex-plugin/plugin.json hooks

# No bytecode / OS junk in the tree (would pollute release zips)
while IFS= read -r -d '' junk; do
  echo "FAIL: junk in tree: $junk" >&2
  fail=1
done < <(find . \( -path './.git' -o -path './.venv' -o -path './dist' \
            -o -path './node_modules' -o -path './mcp-servers/*/.venv' \) -prune -o \
            -type d -name __pycache__ -print0 2>/dev/null; \
         find . \( -path './.git' -o -path './.venv' -o -path './dist' \
            -o -path './node_modules' -o -path './mcp-servers/*/.venv' \) -prune -o \
            \( -name '*.py[cod]' -o -name .DS_Store \) -print0 2>/dev/null)

if ! python3 -c "import yaml" >/dev/null 2>&1; then
  echo "FAIL: PyYAML is required for YAML validation (pip install pyyaml)" >&2
  fail=1
fi

for skill in skills/*/SKILL.md; do
  [[ -f "$skill" ]] || continue
  skill_dir="$(dirname "$skill")"
  skill_name="$(basename "$skill_dir")"
  if python3 - "$skill" "$skill_name" <<'PY'
import pathlib, re, sys
p = pathlib.Path(sys.argv[1])
expected = sys.argv[2]
t = p.read_text(encoding="utf-8")
m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", t, re.S)
if not m:
    sys.exit(1)
fm = m.group(1)
nm = re.search(r"(?m)^name:\s*(\S+)", fm)
dm = re.search(r"(?m)^description:\s*", fm)
if not nm or nm.group(1) != expected or not dm:
    sys.exit(1)
for link in re.findall(r"\[[^\]]*\]\(([^)]+)\)", t):
    if link.startswith(("http://", "https://", "#")):
        continue
    if not (p.parent / link).resolve().exists():
        print(f"broken link in {p}: {link}", file=sys.stderr)
        sys.exit(1)
PY
  then echo "OK: $skill"; else echo "FAIL: $skill" >&2; fail=1; fi

  yaml_file="$skill_dir/agents/openai.yaml"
  if [[ -f "$yaml_file" ]] && python3 -c "import sys,yaml; yaml.safe_load(open(sys.argv[1], encoding='utf-8'))" "$yaml_file" 2>/dev/null; then
    echo "OK: $yaml_file"
  else
    echo "FAIL: $yaml_file" >&2
    fail=1
  fi

  if [[ -f "$skill_dir/scripts/validate.sh" ]]; then
    if bash "$skill_dir/scripts/validate.sh" >/dev/null; then
      echo "OK: $skill_dir/scripts/validate.sh"
    else
      echo "FAIL: $skill_dir/scripts/validate.sh" >&2
      fail=1
    fi
  else
    echo "FAIL: missing $skill_dir/scripts/validate.sh" >&2
    fail=1
  fi
done

# Command frontmatter + referenced plugin paths
for cmd in commands/*.md; do
  [[ -f "$cmd" ]] || continue
  if python3 - "$cmd" "$ROOT" <<'PY'
import pathlib, re, sys
p = pathlib.Path(sys.argv[1])
root = pathlib.Path(sys.argv[2])
t = p.read_text(encoding="utf-8")
m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", t, re.S)
if not m:
    sys.exit(1)
fm = m.group(1)
nm = re.search(r"(?m)^name:\s*(\S+)", fm)
dm = re.search(r"(?m)^description:\s*", fm)
if not nm or nm.group(1) != p.stem or not dm:
    sys.exit(1)
for ref in re.findall(r"`((?:skills|hooks|scripts|agents)/[^`]+)`", t):
    if not (root / ref).exists():
        print(f"broken path in {p.name}: {ref}", file=sys.stderr)
        sys.exit(1)
PY
  then
    echo "OK: $cmd"
  else
    echo "FAIL: $cmd" >&2
    fail=1
  fi
done

# Host subagents
for agent in agents/*.md; do
  [[ -f "$agent" ]] || continue
  if python3 - "$agent" <<'PY'
import re, sys
t = open(sys.argv[1], encoding="utf-8").read()
m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", t, re.S)
sys.exit(0 if m and re.search(r"(?m)^name:\s*\S+", m.group(1)) and re.search(r"(?m)^description:\s*", m.group(1)) else 1)
PY
  then
    echo "OK: $agent"
  else
    echo "FAIL: $agent" >&2
    fail=1
  fi
done

# GHA checker self-check and repo workflow linting
if python3 -Bu skills/gh-actions/scripts/check_gh_actions.py --self-check; then
  echo "OK: check_gh_actions.py --self-check"
else
  echo "FAIL: check_gh_actions.py --self-check" >&2
  fail=1
fi

if python3 -Bu hooks/scripts/post_tool_hook.py --self-check; then
  echo "OK: post_tool_hook.py --self-check"
else
  echo "FAIL: post_tool_hook.py --self-check" >&2
  fail=1
fi

for hook in intensity repo_map; do
  if python3 -Bu "hooks/scripts/$hook.py" --self-check; then
    echo "OK: $hook.py --self-check"
  else
    echo "FAIL: $hook.py --self-check" >&2
    fail=1
  fi
done

if python3 - "$ROOT" <<'PY'
import json, re, sys
from pathlib import Path
root = Path(sys.argv[1])
want = {
    "hooks/cursor-hooks.json": {"sessionStart": "session-start", "beforeSubmitPrompt": "prompt"},
    "hooks/hooks.json": {
        "SessionStart": "session-start", "UserPromptSubmit": "prompt", "SubagentStart": "subagent",
    },
}
bad = []
for rel, events in want.items():
    hooks = json.loads((root / rel).read_text(encoding="utf-8"))["hooks"]
    commands = {
        event: [
            cmd.replace('"', "")
            for item in items
            for cmd in [item.get("command", "")] + [h.get("command", "") for h in item.get("hooks", [])]
            if cmd
        ]
        for event, items in hooks.items()
    }
    host = "cursor" if "cursor" in rel else "claude"
    for cmds in commands.values():
        for script in re.findall(r"hooks/scripts/[\w.-]+", " ".join(cmds)):
            if not (root / script).is_file():
                bad.append(f"{rel}: {script} missing")
        for cmd in cmds:
            if cmd.split()[-1] != host:
                bad.append(f"{rel}: '{cmd}' must end with host argument {host}")
    for event, arg in events.items():
        if not any(f"hooks/scripts/intensity.py {arg}" in c for c in commands.get(event, [])):
            bad.append(f"{rel}: {event} does not run intensity.py {arg}")
for b in bad:
    print(f"FAIL: {b}", file=sys.stderr)
sys.exit(1 if bad else 0)
PY
then
  echo "OK: hook configs wire intensity session/prompt/subagent"
else
  fail=1
fi

if python3 - "$ROOT/.mcp.json" <<'PY'
import json, sys
servers = json.load(open(sys.argv[1], encoding="utf-8"))["mcpServers"]
sonar = servers["sonarqube"]
ok = sonar.get("command") == "bash" and sonar.get("args") == ["${CLAUDE_PLUGIN_ROOT}/mcp-servers/sonarqube/run.sh"]
tg = servers.get("terragrunt-docs", {})
ok = ok and tg.get("url") == "https://mcp.docs.terragrunt.com/mcp" and tg.get("type") == "http"
sys.exit(0 if ok else 1)
PY
then
  echo "OK: .mcp.json sonarqube runs from \${CLAUDE_PLUGIN_ROOT}; terragrunt-docs wired"
else
  echo "FAIL: .mcp.json sonarqube must be bash \${CLAUDE_PLUGIN_ROOT}/mcp-servers/sonarqube/run.sh; terragrunt-docs must be type http" >&2
  fail=1
fi

if python3 - "$ROOT" <<'PY'
import pathlib, re, sys
builtin = {"Read", "Grep", "Glob", "WebFetch", "WebSearch", "Bash", "Edit", "Write", "Agent"}
bad = []
for path in sorted(pathlib.Path(sys.argv[1], "agents").glob("*.md")):
    head = re.match(r"\A---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), re.S)
    tools = re.findall(r'^\s+- "([^"]+)"$', head.group(1), re.M) if head else []
    if not builtin & set(tools):
        bad.append(path.name)
for name in bad:
    print(f"FAIL: agents/{name} needs a tools: list with Claude Code names (readonly is Cursor-only)", file=sys.stderr)
sys.exit(1 if bad else 0)
PY
then
  echo "OK: agents list Claude Code tool names"
else
  fail=1
fi

for wf in .github/workflows/*.yml .github/workflows/*.yaml; do
  [[ -f "$wf" ]] || continue
  if ./skills/gh-actions/scripts/validate.sh "$wf"; then
    echo "OK: $wf"
  else
    echo "FAIL: $wf" >&2
    fail=1
  fi
done

# Read-only SonarQube MCP (official mcp SDK)
SONAR_PY=python3
if [[ -x mcp-servers/sonarqube/.venv/bin/python ]]; then
  SONAR_PY=mcp-servers/sonarqube/.venv/bin/python
fi
if ! "$SONAR_PY" -c "import mcp" >/dev/null 2>&1; then
  echo "FAIL: mcp SDK missing. Run mcp-servers/sonarqube/run.sh once (creates .venv) or: python3 -m venv mcp-servers/sonarqube/.venv && mcp-servers/sonarqube/.venv/bin/pip install -r mcp-servers/sonarqube/requirements.txt" >&2
  fail=1
elif "$SONAR_PY" -Bu mcp-servers/sonarqube/test_client.py; then
  echo "OK: mcp-servers/sonarqube tests"
else
  echo "FAIL: mcp-servers/sonarqube tests" >&2
  fail=1
fi

[[ -f LICENSE ]] && echo "OK: LICENSE" || { echo "FAIL: LICENSE" >&2; fail=1; }

[[ "$fail" -eq 0 ]] && echo "All checks passed." || { echo "Validation failed." >&2; exit 1; }
