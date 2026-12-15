#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL="$(cd "$DIR/.." && pwd)"

fail=0
for f in SKILL.md agents/openai.yaml \
         references/testing-frameworks.md references/module-patterns.md \
         references/security-compliance.md references/state-management.md \
         references/code-patterns.md references/code-intelligence-lsp.md \
         references/quick-reference.md references/search-import.md \
         references/stacks.md; do
  if [[ ! -f "$SKILL/$f" ]]; then
    echo "FAIL: missing $SKILL/$f" >&2
    fail=1
  else
    echo "OK:   $f"
  fi
done

if [[ -f "$SKILL/references/ci-cd-workflows.md" ]]; then
  echo "FAIL: CI/CD reference must not ship ($SKILL/references/ci-cd-workflows.md)" >&2
  fail=1
else
  echo "OK:   no ci-cd-workflows.md"
fi

if python3 - "$SKILL" <<'PY'
import pathlib, re, sys
root = pathlib.Path(sys.argv[1])
bad = []
for p in root.rglob("*.md"):
    t = p.read_text(encoding="utf-8")
    if "ci-cd-workflows.md" in t:
        bad.append(str(p.relative_to(root)))
if bad:
    print("ci-cd-workflows.md cited in: " + ", ".join(bad), file=sys.stderr)
    sys.exit(1)
PY
then
  echo "OK:   no ci-cd-workflows.md citations"
else
  echo "FAIL: leftover ci-cd-workflows.md citations" >&2
  fail=1
fi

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
    and re.search(r"(?m)^name:\s*terraform-hcl\s*$", m.group(1))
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
echo "terraform: structure OK"
