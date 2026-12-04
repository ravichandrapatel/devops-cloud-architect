#!/usr/bin/env python3
"""Intensity hooks: inject the level-filtered ruleset, track level switches,
and pass the ruleset to subagents. Never blocks; always exits 0.

Usage: intensity.py session-start|prompt|subagent [cursor|copilot|claude]
       intensity.py --self-check
The host argument picks the output shape; Codex uses the claude shape.
Copilot loads the same hooks/hooks.json as Claude Code, so "claude" becomes
"copilot" when Copilot's COPILOT_PLUGIN_ROOT is set.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1] / "skills" / "intensity" / "SKILL.md"
MODES = ("lite", "full", "ultra")
HOSTS = ("cursor", "copilot", "claude")
DEFAULT_MODE = "full"
STDIN_TIMEOUT_SEC = 1.0
MAP_TIMEOUT_SEC = 3
LEVEL_ROW = re.compile(r"^\|\s*\*\*(\w+)\*\*\s*\|")
FRONTMATTER = re.compile(r"\A---\r?\n.*?\r?\n---\r?\n", re.S)


def _env(name: str) -> str:
    return os.environ.get(name, "").strip()


def normalize(mode: object) -> str | None:
    value = str(mode or "").strip().lower()
    return value if value in MODES or value == "off" else None


def config_dir() -> Path:
    if _env("XDG_CONFIG_HOME"):
        base = Path(_env("XDG_CONFIG_HOME"))
    elif sys.platform == "win32":
        base = Path(_env("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        base = Path.home() / ".config"
    return base / "devops-cloud-architect"


def default_mode() -> str:
    env = normalize(_env("DCA_INTENSITY"))
    if env:
        return env
    try:
        cfg = json.loads((config_dir() / "config.json").read_text(encoding="utf-8-sig"))
        configured = normalize(cfg.get("defaultMode"))
        if configured:
            return configured
    except (OSError, ValueError, AttributeError):
        pass
    return DEFAULT_MODE


def project_dir(data: dict) -> str:
    roots = data.get("workspace_roots") or []
    for value in (_env("CLAUDE_PROJECT_DIR"), _env("CURSOR_PROJECT_DIR"), data.get("cwd"), *roots[:1]):
        if isinstance(value, str) and value.strip():
            return value
    return os.getcwd()


def state_path(data: dict) -> Path:
    # shortcut: one level per project dir; two sessions in one repo share it, key by session_id if that matters.
    key = hashlib.sha256(os.path.normpath(project_dir(data)).encode("utf-8")).hexdigest()
    return config_dir() / "state" / key


def read_mode(data: dict) -> str | None:
    try:
        return normalize(state_path(data).read_text(encoding="utf-8"))
    except OSError:
        return None


def write_mode(data: dict, mode: str) -> None:
    try:
        path = state_path(data)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(mode, encoding="utf-8")
    except OSError:
        pass


def ruleset(mode: str) -> str:
    body = FRONTMATTER.sub("", SKILL.read_text(encoding="utf-8"), count=1).strip()
    kept = []
    for line in body.splitlines():
        row = LEVEL_ROW.match(line)
        if row and row.group(1).lower() in MODES and row.group(1).lower() != mode:
            continue
        kept.append(line)
    return "\n".join(kept)


def active_context(mode: str, header: str) -> str:
    return f"INTENSITY {header} — level: {mode}\n\n{ruleset(mode)}"


def repo_map(data: dict) -> str:
    if _env("DCA_REPO_MAP") == "0":
        return ""
    try:
        proc = subprocess.run(
            [sys.executable, "-B", str(HERE / "repo_map.py"), project_dir(data)],
            capture_output=True,
            text=True,
            timeout=MAP_TIMEOUT_SEC,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return proc.stdout.strip() if proc.returncode == 0 else ""


def parse_prompt(prompt: str) -> tuple[str, str | None]:
    """Return (action, mode). action: none | set | off | bare."""
    text = prompt.strip().lower()
    if text.rstrip(".!? ") == "normal mode":
        return "off", "off"
    parts = text.split()
    if not parts:
        return "none", None
    cmd = parts[0]
    if cmd.startswith("/") and ":" in cmd:
        cmd = "/" + cmd.split(":", 1)[1]
    if cmd in ("/lite", "/full", "/ultra"):
        return "set", cmd[1:]
    if cmd != "/mode":
        return "none", None
    arg = normalize(parts[1]) if len(parts) > 1 else None
    if arg == "off":
        return "off", "off"
    if arg:
        return "set", arg
    return "bare", None


def resolve_host(arg: str) -> str:
    where = arg if arg in HOSTS else "claude"
    return "copilot" if where == "claude" and _env("COPILOT_PLUGIN_ROOT") else where


def emit(event: str, context: str, where: str) -> None:
    out: dict
    if where == "copilot":
        out = {"additionalContext": context} if context else {}
    elif where == "cursor":
        out = {"additional_context": context} if context else {}
        if event == "UserPromptSubmit":
            out["continue"] = True
    else:
        out = {"hookSpecificOutput": {"hookEventName": event, "additionalContext": context}} if context else {}
    sys.stdout.write(json.dumps(out))


def session_start(data: dict, where: str) -> None:
    compacting = data.get("source") == "compact" or data.get("trigger") == "compact"
    mode = (read_mode(data) or "off") if compacting else default_mode()
    write_mode(data, mode)
    if mode == "off":
        emit("SessionStart", "", where)
        return
    context = active_context(mode, "ACTIVE")
    found = repo_map(data)
    emit("SessionStart", context + ("\n\n" + found if found else ""), where)


def prompt_submit(data: dict, where: str) -> None:
    action, mode = parse_prompt(str(data.get("prompt") or ""))
    if action == "none":
        emit("UserPromptSubmit", "", where)
        return
    if action == "off":
        write_mode(data, "off")
        emit("UserPromptSubmit", "INTENSITY OFF: stop applying the intensity rules for this session.", where)
        return
    if action == "bare":
        live = read_mode(data)
        if live and live != "off":
            emit("UserPromptSubmit", f"INTENSITY ACTIVE — level: {live}", where)
            return
        mode = default_mode() if default_mode() != "off" else DEFAULT_MODE
    write_mode(data, mode)
    emit("UserPromptSubmit", active_context(mode, "CHANGED"), where)


def subagent_start(data: dict, where: str) -> None:
    mode = read_mode(data)
    pattern = _env("DCA_INTENSITY_SUBAGENT_MATCHER")
    agent_type = str(data.get("agent_type") or "")
    if not mode or mode == "off":
        emit("SubagentStart", "", where)
        return
    if pattern and agent_type:
        try:
            if not re.search(pattern, agent_type, re.I):
                emit("SubagentStart", "", where)
                return
        except re.error:
            pass
    emit("SubagentStart", ruleset(mode), where)


def read_payload() -> dict:
    box: dict = {}
    reader = threading.Thread(target=lambda: box.setdefault("raw", sys.stdin.read()), daemon=True)
    reader.start()
    reader.join(STDIN_TIMEOUT_SEC)
    raw = str(box.get("raw") or "").lstrip("\ufeff")
    try:
        data = json.loads(raw) if raw.strip() else {}
    except ValueError:
        data = {}
    return data if isinstance(data, dict) else {}


def _self_check() -> None:
    import tempfile

    for mode in MODES:
        body = ruleset(mode)
        assert f"| **{mode}** |" in body, mode
        assert not any(f"| **{o}** |" in body for o in set(MODES) - {mode}), mode
        assert not body.startswith("---"), "frontmatter leaked"
    assert parse_prompt("/lite") == ("set", "lite")
    assert parse_prompt("/mode ultra") == ("set", "ultra")
    assert parse_prompt("/mode off") == ("off", "off")
    assert parse_prompt("Normal mode.") == ("off", "off")
    assert parse_prompt("/mode") == ("bare", None)
    assert parse_prompt("add a normal mode toggle") == ("none", None)
    assert parse_prompt("/modest") == ("none", None)
    assert parse_prompt("/devops-cloud-architect:ultra") == ("set", "ultra")
    assert parse_prompt("/devops-cloud-architect:mode lite") == ("set", "lite")

    import contextlib
    import io

    def shape(event: str, context: str, where: str) -> dict:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            emit(event, context, where)
        return json.loads(buf.getvalue())

    assert shape("SessionStart", "x", "cursor") == {"additional_context": "x"}
    assert shape("UserPromptSubmit", "", "cursor") == {"continue": True}
    assert shape("SessionStart", "x", "copilot") == {"additionalContext": "x"}
    assert shape("SubagentStart", "x", "copilot") == {"additionalContext": "x"}
    assert shape("UserPromptSubmit", "x", "copilot") == {"additionalContext": "x"}
    os.environ["COPILOT_PLUGIN_ROOT"] = "/p"
    assert resolve_host("claude") == "copilot" and resolve_host("") == "copilot"
    assert resolve_host("cursor") == "cursor"
    os.environ.pop("COPILOT_PLUGIN_ROOT")
    assert resolve_host("claude") == "claude"
    assert shape("SubagentStart", "x", "claude")["hookSpecificOutput"] == {
        "hookEventName": "SubagentStart", "additionalContext": "x",
    }
    assert shape("UserPromptSubmit", "", "claude") == {}
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["XDG_CONFIG_HOME"] = tmp
        os.environ.pop("DCA_INTENSITY", None)
        data = {"cwd": tmp}
        assert default_mode() == "full"
        write_mode(data, "ultra")
        assert read_mode(data) == "ultra"
        os.environ["DCA_INTENSITY"] = "off"
        assert default_mode() == "off"
        os.environ.pop("DCA_INTENSITY")
    print("intensity self-check OK")


def main() -> int:
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "--self-check":
        _self_check()
        return 0
    handlers = {"session-start": session_start, "prompt": prompt_submit, "subagent": subagent_start}
    handler = handlers.get(arg)
    if handler is None:
        return 0
    where = resolve_host(sys.argv[2] if len(sys.argv) > 2 else "")
    try:
        handler(read_payload(), where)
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    # A host that never closes stdin leaves the reader thread blocked; exit without joining it.
    os._exit(code)
