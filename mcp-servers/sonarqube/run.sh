#!/usr/bin/env bash
# Create .venv if needed, install the pinned SDK, then run the stdio server.
# Logs only on stderr — stdout is MCP NDJSON.
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$DIR/.venv"
PY="$VENV/bin/python"
REQ="$DIR/requirements.txt"
STAMP="$VENV/.requirements.sha256"

if ! command -v python3 >/dev/null 2>&1; then
  echo "sonarqube MCP: python3 is required" >&2
  exit 1
fi

req_hash="$(python3 -c "import hashlib, pathlib, sys; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())" "$REQ")"

if [[ ! -x "$PY" ]]; then
  echo "sonarqube MCP: creating venv at $VENV" >&2
  python3 -m venv "$VENV"
fi

if [[ ! -f "$STAMP" ]] || [[ "$(cat "$STAMP")" != "$req_hash" ]]; then
  echo "sonarqube MCP: installing $REQ" >&2
  "$PY" -m pip install -r "$REQ" >&2
  printf '%s\n' "$req_hash" > "$STAMP"
fi

exec "$PY" -uB "$DIR/server.py"
