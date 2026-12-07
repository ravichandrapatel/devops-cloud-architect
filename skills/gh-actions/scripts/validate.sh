#!/usr/bin/env bash
# Skill-owned validator. No args = structure check; with args = check_gh_actions.py.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL="$(cd "$DIR/.." && pwd)"

if [[ $# -lt 1 ]]; then
  fail=0
  for f in SKILL.md agents/openai.yaml rules-catalog.md references/examples.md scripts/check_gh_actions.py; do
    if [[ ! -f "$SKILL/$f" ]]; then
      echo "FAIL: missing $SKILL/$f" >&2
      fail=1
    else
      echo "OK:   $f"
    fi
  done
  if ! python3 -c "import sys,yaml; yaml.safe_load(open(sys.argv[1]))" "$SKILL/agents/openai.yaml" 2>/dev/null; then
    echo "FAIL: agents/openai.yaml invalid (or PyYAML missing)" >&2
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
  echo "gh-actions: structure OK (pass workflow paths to lint YAML)"
  exit 0
fi

exec python3 "$DIR/check_gh_actions.py" "$@"
