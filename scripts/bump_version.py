#!/usr/bin/env python3
"""Set or check the plugin version in every host manifest.

Usage: bump_version.py <X.Y.Z>   rewrite the version in each manifest
       bump_version.py --check   fail unless every manifest has the same semver

Claude Code only ships an update when this version changes, so bump it on every
release. The marketplace entry carries no version; Claude Code reads plugin.json.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = (".claude-plugin/plugin.json", ".cursor-plugin/plugin.json", ".codex-plugin/plugin.json")
MARKETPLACE = ".claude-plugin/marketplace.json"
SEMVER = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$")
VERSION_FIELD = re.compile(r'("version"\s*:\s*")[^"]*(")')


def versions() -> dict[str, str | None]:
    return {rel: json.loads((ROOT / rel).read_text(encoding="utf-8")).get("version") for rel in MANIFESTS}


def check() -> list[str]:
    found = versions()
    bad = [f"{rel}: version {v!r} is not semver" for rel, v in found.items() if not SEMVER.match(str(v))]
    if len(set(found.values())) > 1:
        bad.append(f"manifest versions differ: {found}")
    market = json.loads((ROOT / MARKETPLACE).read_text(encoding="utf-8"))
    if any("version" in entry for entry in market.get("plugins", [])):
        bad.append(f"{MARKETPLACE}: remove version from plugin entries; Claude Code reads plugin.json")
    return bad


def bump(new: str) -> None:
    if not SEMVER.match(new):
        raise SystemExit(f"FAIL: {new!r} is not semver (X.Y.Z)")
    for rel in MANIFESTS:
        path = ROOT / rel
        text = path.read_text(encoding="utf-8")
        updated, count = VERSION_FIELD.subn(rf"\g<1>{new}\g<2>", text, count=1)
        if count != 1 or json.loads(updated).get("version") != new:
            raise SystemExit(f"FAIL: no version field to rewrite in {rel}")
        path.write_text(updated, encoding="utf-8")
        print(f"{rel}: {new}")


def main(argv: list[str]) -> int:
    if argv == ["--check"]:
        bad = check()
        for line in bad:
            print(f"FAIL: {line}", file=sys.stderr)
        if not bad:
            print(f"OK: every manifest is at {next(iter(versions().values()))}")
        return 1 if bad else 0
    if len(argv) == 1 and not argv[0].startswith("-"):
        bump(argv[0])
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
