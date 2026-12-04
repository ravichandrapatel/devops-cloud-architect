#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL="$(cd "$DIR/.." && pwd)"
ROOT="$(cd "$SKILL/../.." && pwd)"

fail=0
for f in SKILL.md agents/openai.yaml; do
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

# The session hook filters this body by level; every level needs its table row.
if ! python3 -B - "$ROOT/hooks/scripts" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
import intensity
for mode in ("lite", "full", "ultra"):
    body = intensity.ruleset(mode)
    assert f"| **{mode}** |" in body, mode
    others = {"lite", "full", "ultra"} - {mode}
    assert not any(f"| **{o}** |" in body for o in others), mode
PY
then
  echo "FAIL: level rows in SKILL.md do not filter cleanly" >&2
  fail=1
else
  echo "OK:   level rows filter by mode"
fi

[[ "$fail" -eq 0 ]] || exit 1
echo "intensity: structure OK"
