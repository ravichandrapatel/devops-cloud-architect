#!/usr/bin/env bash
# Package checks: manifests, skills, commands, agents, hooks, links, no cache junk.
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
for f in plugin.json .cursor-plugin/plugin.json .claude-plugin/plugin.json \
         .codex-plugin/plugin.json .mcp.json mcp.json hooks/hooks.json \
         hooks/claude-hooks.json; do
  [[ -f "$f" ]] || { echo "FAIL: missing $f" >&2; fail=1; continue; }
  check_json "$f"
done

# Agent Plugins 1.0 root lists only extensions; skills/ and mcp.json are convention.
path_exists plugin.json extensions com.openai hooks
path_exists plugin.json extensions com.anthropic.claude-code hooks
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

# Generated Copilot namespace (not committed): commands + researcher + hooks
if python3 "$ROOT/scripts/package.py" --check; then
  echo "OK: package.py --check (copilot layout)"
else
  echo "FAIL: package.py --check" >&2
  fail=1
fi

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
if python3 -Bu skills/gha/scripts/check_gha.py --self-check; then
  echo "OK: check_gha.py --self-check"
else
  echo "FAIL: check_gha.py --self-check" >&2
  fail=1
fi

if python3 -Bu hooks/scripts/post_tool_hook.py --self-check; then
  echo "OK: post_tool_hook.py --self-check"
else
  echo "FAIL: post_tool_hook.py --self-check" >&2
  fail=1
fi

if python3 - "$ROOT/mcp.json" "$ROOT/.mcp.json" <<'PY'
import json, sys
ap = json.load(open(sys.argv[1], encoding="utf-8"))
host = json.load(open(sys.argv[2], encoding="utf-8"))
sonar = ap["mcpServers"]["sonarqube"]
ok = (
    sonar.get("type") == "stdio"
    and sonar.get("command") == "./mcp-servers/sonarqube/run.sh"
    and sonar.get("cwd") == "${PLUGIN_ROOT}"
)
url = "https://mcp.docs.terragrunt.com/mcp"
tg_ap = ap["mcpServers"].get("terragrunt-docs", {})
tg_host = host["mcpServers"].get("terragrunt-docs", {})
ok = ok and tg_ap.get("url") == url and tg_ap.get("type") == "streamable-http"
ok = ok and tg_host.get("url") == url and tg_host.get("type") == "http"
sys.exit(0 if ok else 1)
PY
then
  echo "OK: mcp.json sonarqube uses ./run.sh + cwd \${PLUGIN_ROOT}; terragrunt-docs wired"
else
  echo "FAIL: mcp.json sonarqube must be type stdio, command ./mcp-servers/sonarqube/run.sh, cwd \${PLUGIN_ROOT}; terragrunt-docs must be in mcp.json (streamable-http) and .mcp.json (http)" >&2
  fail=1
fi

for wf in .github/workflows/*.yml .github/workflows/*.yaml; do
  [[ -f "$wf" ]] || continue
  if ./skills/gha/scripts/validate.sh "$wf"; then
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
