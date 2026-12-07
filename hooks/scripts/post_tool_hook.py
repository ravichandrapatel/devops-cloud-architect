#!/usr/bin/env python3
"""Post-tool hook: GHA YAML rules + terraform fmt -check. Always exit 0."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "skills" / "gh-actions" / "scripts"))

import check_gh_actions  # noqa: E402

TF_SUFFIXES = (".tf", ".tfvars")
FMT_TIMEOUT_SEC = 3
HOST = ""


def is_tf_path(path: str | Path) -> bool:
    name = Path(str(path).replace("\\", "/")).name.lower()
    return name.endswith(TF_SUFFIXES)


def _emit(report: str, data: dict) -> None:
    if HOST == "copilot":
        print(json.dumps({"additionalContext": report}))
        return
    if HOST == "claude" or data.get("hook_event_name") == "PostToolUse":
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PostToolUse",
                        "additionalContext": report,
                    }
                }
            )
        )
        return
    print(json.dumps({"additional_context": report}))


def _gha_report(path: str) -> str | None:
    if check_gh_actions.yaml is None:
        return None
    if not check_gh_actions.is_gha_path(path) or not Path(path).is_file():
        return None
    findings = check_gh_actions.check_file(path)
    if not findings:
        return None
    return check_gh_actions.format_report(findings)


def _tf_fmt_report(path: str) -> str | None:
    if not is_tf_path(path) or not Path(path).is_file():
        return None
    bin_name = shutil.which("terraform") or shutil.which("tofu")
    if not bin_name:
        return None
    try:
        proc = subprocess.run(
            [bin_name, "fmt", "-check", "-no-color", path],
            capture_output=True,
            text=True,
            timeout=FMT_TIMEOUT_SEC,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode == 0:
        return None
    tool = Path(bin_name).name
    return (
        f"{tool} fmt -check: {path} needs formatting. "
        f"Run: {tool} fmt {path}"
    )


def run_hook(data: dict) -> int:
    path = check_gh_actions._path_from_hook_payload(data)
    parts: list[str] = []
    if path:
        gha = _gha_report(path)
        if gha:
            parts.append(gha)
        tf = _tf_fmt_report(path)
        if tf:
            parts.append(tf)
    if not parts:
        print("{}")
        return 0
    _emit("\n\n".join(parts), data)
    return 0


def _self_check() -> None:
    assert is_tf_path("foo.tf")
    assert is_tf_path(r"mod\main.tfvars")
    assert not is_tf_path("main.tf.json")
    assert not is_tf_path(".github/workflows/ci.yml")
    assert check_gh_actions.is_gha_path(".github/workflows/ci.yml")
    empty = json.dumps({"tool_input": {"path": "/no/such/file.tf"}})
    assert json.loads(empty)


def main() -> int:
    global HOST
    HOST = sys.argv[1] if sys.argv[1:2] in (["cursor"], ["copilot"], ["claude"]) else ""
    if HOST == "claude" and os.environ.get("COPILOT_PLUGIN_ROOT", "").strip():
        HOST = "copilot"
    if sys.argv[1:] == ["--self-check"]:
        _self_check()
        print("post_tool_hook self-check OK")
        return 0
    raw = sys.stdin.read()
    if not raw.strip():
        print("{}")
        return 0
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        print("{}")
        return 0
    if not isinstance(data, dict):
        print("{}")
        return 0
    try:
        return run_hook(data)
    except Exception:
        print("{}")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
