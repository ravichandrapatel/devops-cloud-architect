#!/usr/bin/env bash
# Package this plugin for a host. Copilot's com.github.copilot/ layout is generated.
# Usage: package.sh [--target all|ap|copilot|cursor|claude|codex] [--out PATH] [--stage] [--skip-validate]
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

TARGET="all"
OUT=""
STAGE=0
SKIP_VALIDATE=0
CHECK=0
PY_ARGS=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      TARGET="${2:?}"
      PY_ARGS+=(--target "$TARGET")
      shift 2
      ;;
    --out)
      OUT="${2:?}"
      PY_ARGS+=(--out "$OUT")
      shift 2
      ;;
    --stage)
      STAGE=1
      PY_ARGS+=(--stage)
      shift
      ;;
    --check)
      CHECK=1
      PY_ARGS+=(--check)
      shift
      ;;
    --skip-validate)
      SKIP_VALIDATE=1
      shift
      ;;
    -h|--help)
      sed -n '2,3p' "$0"
      echo "  --target all|ap|copilot|cursor|claude|codex   (default: all; ap = spec-strict)"
      echo "  --out PATH                                    zip path"
      echo "  --stage                                       write com.github.copilot/ into the tree"
      echo "  --check                                       verify generated Copilot layout only"
      echo "  --skip-validate                               skip scripts/validate.sh"
      exit 0
      ;;
    *)
      # Positional zip path (old interface): package.sh dist/foo.zip
      if [[ -z "$OUT" && "$1" != -* ]]; then
        OUT="$1"
        PY_ARGS+=(--out "$OUT")
        shift
        continue
      fi
      echo "Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

if [[ "$SKIP_VALIDATE" -eq 0 && "$CHECK" -eq 0 ]]; then
  "$ROOT/scripts/validate.sh"
fi

exec python3 "$ROOT/scripts/package.py" "${PY_ARGS[@]}"
