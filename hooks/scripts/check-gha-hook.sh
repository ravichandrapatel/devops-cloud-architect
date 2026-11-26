#!/usr/bin/env bash
# Thin wrapper: prefer python3 hooks/scripts/post_tool_hook.py from hooks.json.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
HOOK="$ROOT/hooks/scripts/post_tool_hook.py"
if ! command -v python3 >/dev/null 2>&1 || [[ ! -f "$HOOK" ]]; then
  printf '{}\n'
  exit 0
fi
exec python3 "$HOOK"
