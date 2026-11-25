#!/usr/bin/env bash
# Build a release zip after validate. Excludes caches, venvs, env files, OS junk.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

"$ROOT/scripts/validate.sh"

OUT="${1:-"$ROOT/dist/devops-cloud-architect.zip"}"
mkdir -p "$(dirname "$OUT")"
rm -f "$OUT"

python3 - "$ROOT" "$OUT" <<'PY'
import os, sys, zipfile
from pathlib import Path

root = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()

SKIP_DIR = {
    ".git", "dist", ".venv", "venv", "node_modules",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
}
SKIP_NAME = {".DS_Store", "Thumbs.db", ".env"}
SKIP_SUFFIX = {".pyc", ".pyo", ".log", ".tmp", ".zip"}

def keep(path: Path) -> bool:
    rel = path.relative_to(root)
    if any(p in SKIP_DIR for p in rel.parts):
        return False
    if path.name in SKIP_NAME:
        return False
    if path.name.startswith(".env.") and path.name != ".env.example":
        return False
    if path.suffix in SKIP_SUFFIX:
        return False
    return True

count = 0
with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for dirpath, dirnames, filenames in os.walk(root):
        p = Path(dirpath)
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIR and keep(p / d)]
        for name in filenames:
            fp = p / name
            if not keep(fp):
                continue
            arc = str(fp.relative_to(root)).replace(os.sep, "/")
            zf.write(fp, arcname=arc)
            count += 1

def is_junk(name: str) -> bool:
    base = name.rsplit("/", 1)[-1]
    if "__pycache__" in name or name.endswith((".pyc", ".pyo", ".DS_Store")):
        return True
    if base == ".env":
        return True
    if base.startswith(".env.") and base != ".env.example":
        return True
    return False

bad = [i.filename for i in zipfile.ZipFile(out).infolist() if is_junk(i.filename)]
if bad:
    raise SystemExit(f"FAIL: archive contains excluded junk: {bad[:5]}")
print(f"OK: {out} ({out.stat().st_size} bytes, {count} entries)")
PY
