#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL="$(cd "$DIR/.." && pwd)"

fail=0
for f in SKILL.md agents/openai.yaml references/quick-reference.md \
         references/error-no-silent-exceptions.md \
         references/perf-list-comprehension.md \
         references/perf-generator-expression.md \
         references/perf-dict-get.md \
         references/perf-set-lookup.md \
         references/perf-str-join.md \
         references/async-gather.md \
         references/async-create-task.md \
         references/async-context-manager.md \
         references/async-semaphore.md \
         references/design-philosophy.md \
         references/design-single-responsibility.md \
         references/design-dependency-injection.md \
         references/design-no-global-singleton.md \
         references/solid-ocp.md \
         references/solid-lsp.md \
         references/solid-isp.md \
         references/design-pure-functions.md \
         references/design-early-return.md \
         references/doc-docstring.md \
         references/doc-type-hints.md \
         references/validation-pydantic.md \
         references/oop-composition-over-inheritance.md \
         references/oop-dataclass.md \
         references/oop-protocol.md \
         references/oop-property.md; do
  if [[ ! -f "$SKILL/$f" ]]; then
    echo "FAIL: missing $SKILL/$f" >&2
    fail=1
  else
    echo "OK:   $f"
  fi
done

if [[ -f "$SKILL/references/tooling.md" ]] || [[ -d "$SKILL/../tooling" ]]; then
  echo "FAIL: tooling skill must not ship (coding-standards only)" >&2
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
    and re.search(r"(?m)^name:\s*python-standards\s*$", m.group(1))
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
echo "python: structure OK"
