#!/usr/bin/env python3
"""Build host-specific plugin zips from one source tree.

Source of truth: skills/, commands/, agents/, hooks/, mcp.json, .mcp.json.
Copilot's com.github.copilot/ namespace is generated, not edited by hand.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

TARGETS = ("all", "ap", "copilot", "cursor", "claude", "codex")

SKIP_DIR = {
    ".git",
    "dist",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "com.github.copilot",  # generated; rebuilt per target
}
SKIP_NAME = {".DS_Store", "Thumbs.db", ".env", "AGENTS.md"}
SKIP_SUFFIX = {".pyc", ".pyo", ".log", ".tmp", ".zip"}

# Relative paths kept for a slim host zip. "all" copies the whole tree instead.
# AP 1.0 portable set is plugin.json + skills/ + mcp.json. mcp-servers/ is the
# bundled stdio payload referenced by mcp.json (`./mcp-servers/...`).
AP_TOP_ALLOWED = {
    "plugin.json",
    "LICENSE",
    "README.md",
    ".env.example",
    "skills",
    "mcp.json",
    "mcp-servers",
}
HOST_KEEP = {
    "ap": set(AP_TOP_ALLOWED),
    "copilot": {
        "plugin.json",
        "LICENSE",
        "README.md",
        ".env.example",
        "docs",
        "skills",
        "mcp.json",
        "mcp-servers",
        "hooks/scripts",
    },
    "cursor": {
        "plugin.json",
        ".cursor-plugin",
        "LICENSE",
        "README.md",
        ".env.example",
        "docs",
        "skills",
        "commands",
        "agents",
        "hooks",
        ".mcp.json",
        "mcp-servers",
    },
    "claude": {
        "plugin.json",
        ".claude-plugin",
        "LICENSE",
        "README.md",
        ".env.example",
        "docs",
        "skills",
        "commands",
        "agents",
        "hooks",
        ".mcp.json",
        "mcp-servers",
    },
    "codex": {
        "plugin.json",
        ".codex-plugin",
        "LICENSE",
        "README.md",
        ".env.example",
        "docs",
        "skills",
        "commands",
        "agents",
        "hooks",
        ".mcp.json",
        "mcp-servers",
    },
}


def keep_source(path: Path, root: Path) -> bool:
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


def copilot_agent_text(src: str) -> str:
    text = src.replace("`.mcp.json`", "`mcp.json`")
    if re.search(r"(?m)^tools:", text):
        return re.sub(r"(?m)^readonly: true\n?", "", text)
    return text.replace("readonly: true", "tools: ['read', 'search']")


def rewrite_copilot_command(cmd: str) -> str:
    """Resolve plugin-relative ./paths; keep a leading interpreter (python3)."""
    return re.sub(r"(^|[\s])\./", r"\1${PLUGIN_ROOT}/", cmd)


def copilot_hooks_from(cursor_hooks: dict) -> dict:
    data = json.loads(json.dumps(cursor_hooks))
    for items in data.get("hooks", {}).values():
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            item.setdefault("type", "command")
            cmd = item.get("command", "")
            if isinstance(cmd, str):
                item["command"] = rewrite_copilot_command(cmd)
    return data


def write_copilot_namespace(root: Path, dest: Path) -> None:
    commands_src = root / "commands"
    commands_dst = dest / "com.github.copilot" / "commands"
    commands_dst.mkdir(parents=True, exist_ok=True)
    for src in sorted(commands_src.glob("*.md")):
        shutil.copy2(src, commands_dst / src.name)

    agents_dst = dest / "com.github.copilot" / "agents"
    agents_dst.mkdir(parents=True, exist_ok=True)
    for src in sorted((root / "agents").glob("*.md")):
        (agents_dst / f"{src.stem}.agent.md").write_text(
            copilot_agent_text(src.read_text(encoding="utf-8")),
            encoding="utf-8",
        )

    hooks_src = json.loads((root / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    hooks_dst = dest / "com.github.copilot" / "hooks"
    hooks_dst.mkdir(parents=True, exist_ok=True)
    (hooks_dst / "hooks.json").write_text(
        json.dumps(copilot_hooks_from(hooks_src), indent=2) + "\n",
        encoding="utf-8",
    )


def path_allowed(rel: Path, keep: set[str] | None) -> bool:
    if keep is None:
        return True
    rel_s = rel.as_posix()
    for prefix in keep:
        if rel_s == prefix or rel_s.startswith(prefix.rstrip("/") + "/"):
            return True
    return False


def copy_source(root: Path, dest: Path, target: str) -> None:
    keep = None if target == "all" else HOST_KEEP[target]
    for dirpath, dirnames, filenames in os.walk(root):
        p = Path(dirpath)
        dirnames[:] = [
            d for d in dirnames if d not in SKIP_DIR and keep_source(p / d, root)
        ]
        for name in filenames:
            fp = p / name
            if not keep_source(fp, root):
                continue
            rel = fp.relative_to(root)
            if not path_allowed(rel, keep):
                continue
            out = dest / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(fp, out)


def needs_copilot_ns(target: str) -> bool:
    return target in {"all", "copilot"}


def stage_tree(root: Path, dest: Path, target: str) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    copy_source(root, dest, target)
    if needs_copilot_ns(target):
        write_copilot_namespace(root, dest)


def zip_tree(src: Path, out: Path) -> int:
    count = 0
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for dirpath, _, filenames in os.walk(src):
            for name in filenames:
                fp = Path(dirpath) / name
                arc = fp.relative_to(src).as_posix()
                zf.write(fp, arcname=arc)
                count += 1
    return count


def assert_no_junk(archive: Path) -> None:
    bad = []
    with zipfile.ZipFile(archive) as zf:
        for name in zf.namelist():
            base = name.rsplit("/", 1)[-1]
            if "__pycache__" in name or name.endswith((".pyc", ".pyo", ".DS_Store")):
                bad.append(name)
            elif base == ".env":
                bad.append(name)
            elif base.startswith(".env.") and base != ".env.example":
                bad.append(name)
    if bad:
        raise SystemExit(f"FAIL: archive contains excluded junk: {bad[:5]}")


def check_copilot_ns(root: Path, staged: Path) -> None:
    commands = list((root / "commands").glob("*.md"))
    if not commands:
        raise SystemExit("FAIL: no commands/*.md to package")
    for src in commands:
        dest = staged / "com.github.copilot" / "commands" / src.name
        if dest.read_text(encoding="utf-8") != src.read_text(encoding="utf-8"):
            raise SystemExit(f"FAIL: generated {dest.name} does not match commands/{src.name}")
    researcher = (staged / "com.github.copilot" / "agents" / "researcher.agent.md").read_text(
        encoding="utf-8"
    )
    if "tools: ['read', 'search']" not in researcher:
        raise SystemExit("FAIL: Copilot researcher agent missing tools frontmatter")
    if "readonly: true" in researcher:
        raise SystemExit("FAIL: Copilot researcher agent still has Cursor readonly frontmatter")
    if "sonarqube" in researcher.lower():
        raise SystemExit("FAIL: Copilot researcher agent must not mention sonarqube")
    sonar = (staged / "com.github.copilot" / "agents" / "sonar-triage.agent.md").read_text(
        encoding="utf-8"
    )
    if "sonarqube/*" not in sonar:
        raise SystemExit("FAIL: Copilot sonar-triage agent missing sonarqube/* tools")
    if "readonly: true" in sonar:
        raise SystemExit("FAIL: Copilot sonar-triage still has Cursor readonly frontmatter")
    hooks = json.loads(
        (staged / "com.github.copilot" / "hooks" / "hooks.json").read_text(encoding="utf-8")
    )
    cmd = hooks["hooks"]["postToolUse"][0]["command"]
    if "python3" not in cmd or "${PLUGIN_ROOT}/hooks/scripts/post_tool_hook.py" not in cmd:
        raise SystemExit(f"FAIL: Copilot hooks command not rewritten: {cmd}")
    print("OK: generated com.github.copilot/ matches commands/ + agents/ + hooks/")


def check_ap_layout(staged: Path) -> None:
    extra = sorted(p.name for p in staged.iterdir() if p.name not in AP_TOP_ALLOWED)
    if extra:
        raise SystemExit(f"FAIL: AP package has non-portable top-level: {extra}")
    for required in (
        "plugin.json",
        "mcp.json",
        "skills/sonar/SKILL.md",
        "mcp-servers/sonarqube/run.sh",
    ):
        if not (staged / required).is_file():
            raise SystemExit(f"FAIL: AP package missing {required}")
    mcp = json.loads((staged / "mcp.json").read_text(encoding="utf-8"))
    sonar = mcp["mcpServers"]["sonarqube"]
    if sonar.get("type") != "stdio":
        raise SystemExit("FAIL: sonarqube type must be stdio")
    if sonar.get("command") != "./mcp-servers/sonarqube/run.sh":
        raise SystemExit(f"FAIL: sonarqube command must be plugin-relative: {sonar.get('command')}")
    if sonar.get("cwd") != "${PLUGIN_ROOT}":
        raise SystemExit(f"FAIL: sonarqube cwd must be ${{PLUGIN_ROOT}}: {sonar.get('cwd')}")
    print("OK: AP package is portable (plugin.json + skills/ + mcp.json + mcp-servers/)")


def run_check(root: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="dca-package-") as tmp:
        staged = Path(tmp) / "plugin"
        stage_tree(root, staged, "copilot")
        check_copilot_ns(root, staged)
        for required in (
            "plugin.json",
            "mcp.json",
            "skills/sonar/SKILL.md",
            "mcp-servers/sonarqube/run.sh",
            "hooks/scripts/post_tool_hook.py",
            "com.github.copilot/commands/help.md",
        ):
            if not (staged / required).is_file():
                raise SystemExit(f"FAIL: copilot package missing {required}")
        if (staged / "commands").exists():
            raise SystemExit("FAIL: copilot package should not ship root commands/")
        if (staged / ".mcp.json").exists():
            raise SystemExit("FAIL: copilot package should not ship .mcp.json")
        if (staged / "agents").exists():
            raise SystemExit("FAIL: copilot package should not ship root agents/")
        ap = Path(tmp) / "ap"
        stage_tree(root, ap, "ap")
        check_ap_layout(ap)
        if (ap / "com.github.copilot").exists():
            raise SystemExit("FAIL: AP package must not include com.github.copilot/")
        if (ap / "commands").exists() or (ap / "hooks").exists():
            raise SystemExit("FAIL: AP package must not ship commands/ or hooks/")


def default_out(root: Path, target: str) -> Path:
    name = "devops-cloud-architect" if target == "all" else f"devops-cloud-architect-{target}"
    return root / "dist" / f"{name}.zip"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Package this plugin for a host (Copilot layout is generated)."
    )
    parser.add_argument(
        "--target",
        choices=TARGETS,
        default="all",
        help="Host layout. ap = spec-strict portable zip; copilot adds com.github.copilot/",
    )
    parser.add_argument("--out", help="Zip path (default: dist/devops-cloud-architect[-target].zip)")
    parser.add_argument(
        "--stage",
        action="store_true",
        help="Write generated com.github.copilot/ into the source tree (gitignored)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify Copilot + AP layouts in a temp dir; do not write a zip",
    )
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parent.parent
    if args.check:
        run_check(root)
        return 0

    if args.stage:
        write_copilot_namespace(root, root)
        print(f"OK: staged com.github.copilot/ under {root}")
        if args.out is None:
            return 0

    out = Path(args.out).resolve() if args.out else default_out(root, args.target)
    with tempfile.TemporaryDirectory(prefix="dca-package-") as tmp:
        staged = Path(tmp) / "plugin"
        stage_tree(root, staged, args.target)
        if needs_copilot_ns(args.target):
            check_copilot_ns(root, staged)
        count = zip_tree(staged, out)
        assert_no_junk(out)
    print(f"OK: {out} ({out.stat().st_size} bytes, {count} entries, target={args.target})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
