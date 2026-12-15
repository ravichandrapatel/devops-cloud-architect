#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL="$(cd "$DIR/.." && pwd)"
ROOT="$(cd "$SKILL/../.." && pwd)"

fail=0
for f in SKILL.md agents/openai.yaml references/sonar.md; do
  if [[ ! -f "$SKILL/$f" ]]; then
    echo "FAIL: missing $SKILL/$f" >&2
    fail=1
  else
    echo "OK:   $f"
  fi
done

for f in mcp-servers/sonarqube/sonarclient.py mcp-servers/sonarqube/server.py mcp-servers/sonarqube/run.sh mcp-servers/sonarqube/requirements.txt; do
  if [[ ! -f "$ROOT/$f" ]]; then
    echo "FAIL: missing $ROOT/$f" >&2
    fail=1
  else
    echo "OK:   $f"
  fi
done

if ! python3 -c "import sys,yaml; yaml.safe_load(open(sys.argv[1]))" "$SKILL/agents/openai.yaml" 2>/dev/null; then
  echo "FAIL: agents/openai.yaml invalid" >&2
  fail=1
fi

if ! python3 - "$SKILL/SKILL.md" <<'PY'
import re, sys
t = open(sys.argv[1], encoding="utf-8").read()
m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", t, re.S)
sys.exit(
    0
    if m
    and re.search(r"(?m)^name:\s*\S+", m.group(1))
    and re.search(r"(?m)^description:\s*", m.group(1))
    else 1
)
PY
then
  echo "FAIL: SKILL.md frontmatter" >&2
  fail=1
else
  echo "OK:   SKILL.md frontmatter"
fi

[[ "$fail" -eq 0 ]] || exit 1
echo "sonar: structure OK"
