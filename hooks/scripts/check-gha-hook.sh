#!/usr/bin/env bash
# Post-tool hook: lint edited GitHub Actions YAML via check_gha.py hook mode.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CHECKER="$ROOT/skills/gha/scripts/check_gha.py"

if ! command -v python3 >/dev/null 2>&1 || [[ ! -f "$CHECKER" ]]; then
  cat >/dev/null || true
  printf '{}\n'
  exit 0
fi

python3 "$CHECKER" || printf '{}\n'
