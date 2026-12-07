#!/usr/bin/env python3
"""GitHub Actions secure-authoring checker (skill-local engine).

Preferred entrypoint:
  skills/gh-actions/scripts/validate.sh path/to/workflow.yml [...]

Direct CLI:
  python3 check_gh_actions.py path/to/workflow.yml [more.yml ...]

Hook mode (stdin JSON): prints findings as additional_context when YAML fails.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Sequence

try:
    import yaml
    from yaml.nodes import MappingNode, ScalarNode, SequenceNode
except ImportError:  # pragma: no cover
    yaml = None  # type: ignore[assignment]
    MappingNode = SequenceNode = ScalarNode = object  # type: ignore[misc, assignment]

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

FORBIDDEN_ENV_KEYS = {
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "GCP_SERVICE_ACCOUNT_KEY",
    "GOOGLE_APPLICATION_CREDENTIALS",
    "AZURE_CLIENT_SECRET",
    "ARM_CLIENT_SECRET",
}

OIDC_ACTION_RE = re.compile(
    r"(configure-aws-credentials|azure/login|google-github-actions/auth)"
)

SHELL_INJECTION_PATTERNS = [
    re.compile(p)
    for p in [
        r"\$\{\{\s*github\.event\.issue\.title\s*\}\}",
        r"\$\{\{\s*github\.event\.issue\.body\s*\}\}",
        r"\$\{\{\s*github\.event\.pull_request\.title\s*\}\}",
        r"\$\{\{\s*github\.event\.pull_request\.body\s*\}\}",
        r"\$\{\{\s*github\.event\.comment\.body\s*\}\}",
        r"\$\{\{\s*github\.event\.review\.body\s*\}\}",
        r"\$\{\{\s*github\.event\.review_comment\.body\s*\}\}",
        r"\$\{\{\s*github\.event\.pages\..*\.page_name\s*\}\}",
        r"\$\{\{\s*github\.event\.head_commit\.message\s*\}\}",
        r"\$\{\{\s*github\.event\.head_commit\.author\.email\s*\}\}",
        r"\$\{\{\s*github\.event\.head_commit\.author\.name\s*\}\}",
        r"\$\{\{\s*github\.event\.commits\..*\.author\.email\s*\}\}",
        r"\$\{\{\s*github\.event\.commits\..*\.author\.name\s*\}\}",
        r"\$\{\{\s*github\.event\.pull_request\.head\.ref\s*\}\}",
        r"\$\{\{\s*github\.event\.pull_request\.head\.label\s*\}\}",
        r"\$\{\{\s*github\.event\.pull_request\.head\.repo\.default_branch\s*\}\}",
        r"\$\{\{\s*github\.head_ref\s*\}\}",
    ]
]

INPUTS_IN_RUN_RE = re.compile(
    r"\$\{\{\s*(inputs\.|github\.event\.inputs\.)|\$\{inputs\."
)
XTRACE_RE = re.compile(r"(set\s+-x|set\s+-o\s+xtrace|\bxtrace\b)")
PYTHON_RE = re.compile(r"\bpython3?\b")
PYTHON_BIN_RE = re.compile(r"(?:.*/)?python3?(?:\.\d+)?")
# ${{ secrets.* }} or a shell var whose name is SECRET or *_SECRET / SECRET_*.
SECRET_USE_RE = re.compile(
    r"\$\{\{\s*secrets\.[A-Za-z0-9_-]+"
    r"|\$\{(?:[A-Za-z_][A-Za-z0-9_]*_)?SECRET(?:_[A-Za-z0-9_]+)?\}"
    r"|\$(?:[A-Za-z_][A-Za-z0-9_]*_)?SECRET(?:_[A-Za-z0-9_]*)?\b",
    re.IGNORECASE,
)
HTTP_CLIENT_RE = re.compile(r"\b(?:curl|wget)\b")
CURL_PIPE_RE = re.compile(
    r"(?:(?:curl|wget)[\s\S]*\|\s*(?:ba)?sh\b)|(?:(?:ba)?sh\s*<[\s\S]*(?:curl|wget))",
    re.IGNORECASE,
)
NETCAT_RE = re.compile(
    r"(nc|netcat) ([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})"
)
USES_SHA_RE = re.compile(r".*@[0-9a-fA-F]{40}(\s|$|#)")
USES_INTERNAL_RE = re.compile(
    r"^[^@]+/actions/.+@(v[0-9]+|[0-9]+\.[0-9]+\.[0-9]+|"
    r"[A-Za-z0-9._-]+/v[0-9]+(\.[0-9]+\.[0-9]+)?)$"
)
SKIP_PAIR = {
    "GHA_RULE_12": "GHA_RULE_13",
    "GHA_RULE_13": "GHA_RULE_12",
}

GHA_SUFFIXES = (".yml", ".yaml")
GHA_PATH_HINTS = (
    "/.github/workflows/",
    "/.github/actions/",
    "/workflows/",
    "/actions/",
)


# ---------------------------------------------------------------------------
# Findings + pretty pointers
# ---------------------------------------------------------------------------


@dataclass
class Finding:
    rule: str
    message: str
    path: str
    line: int = 1
    col: int = 1
    end_col: int | None = None
    yaml_path: str = ""
    snippet_lines: list[tuple[int, str]] = field(default_factory=list)

    def format(self) -> str:
        loc = f"{self.path}:{self.line}:{self.col}"
        header = f"error[{self.rule}]: {self.message}"
        if self.yaml_path:
            header = f"error[{self.rule}] {self.yaml_path}: {self.message}"
        blocks = [f"{loc}: {header}", "    |"]
        if self.snippet_lines:
            for ln, text in self.snippet_lines:
                blocks.append(f"{ln:>4} | {text}")
            caret_line_no = self.line
            # Align caret under the offending column on the primary line.
            primary = next(
                (t for n, t in self.snippet_lines if n == caret_line_no),
                self.snippet_lines[0][1],
            )
            col = max(self.col, 1)
            width = max((self.end_col or col) - col + 1, 1)
            # Cap caret width to remaining line length for readability.
            width = min(width, max(len(primary) - col + 1, 1))
            blocks.append(f"    | {' ' * (col - 1)}{'^' * width}")
        else:
            blocks.append(f"{self.line:>4} |")
            blocks.append(f"    | {' ' * (self.col - 1)}^")
        return "\n".join(blocks)


# ---------------------------------------------------------------------------
# YAML load with node marks (for exact lines)
# ---------------------------------------------------------------------------


def _gha_loader() -> type:
    class GHALoader(yaml.SafeLoader):
        pass

    bool_tag = "tag:yaml.org,2002:bool"
    cleaned: dict[Any, list[Any]] = {}
    for ch, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items():
        kept = [(tag, regex) for tag, regex in resolvers if tag != bool_tag]
        if kept:
            cleaned[ch] = kept
    GHALoader.yaml_implicit_resolvers = cleaned
    return GHALoader


def _collect_merge_keys(node: Any, marks: list[tuple[int, int]]) -> None:
    """Record `<<` keys before construct_document resolves them away."""
    if isinstance(node, MappingNode):
        for key_node, val_node in node.value:
            if isinstance(key_node, ScalarNode) and key_node.value == "<<":
                mark = key_node.start_mark
                marks.append((mark.line + 1, mark.column + 1))
            _collect_merge_keys(val_node, marks)
    elif isinstance(node, SequenceNode):
        for item in node.value:
            _collect_merge_keys(item, marks)


def load_yaml_doc(text: str) -> tuple[Any, Any, list[tuple[int, int]]]:
    """Return (data, root_node, merge_key_marks). Marks are 1-based (line, col)."""
    if yaml is None:
        raise RuntimeError("PyYAML is required: pip install pyyaml")
    loader = _gha_loader()(text)
    try:
        root = loader.get_single_node()
        marks: list[tuple[int, int]] = []
        _collect_merge_keys(root, marks)
        data = loader.construct_document(root) if root is not None else None
        return data, root, marks
    finally:
        loader.dispose()


def _scalar_key(node: Any) -> Any:
    if isinstance(node, ScalarNode):
        val = node.value
        # Keep keys as strings for path navigation (on/off stay strings via loader).
        return val
    return None


def resolve_node(root: Any, parts: Sequence[Any]) -> Any | None:
    cur = root
    for part in parts:
        if cur is None:
            return None
        if isinstance(cur, MappingNode):
            found = None
            for kn, vn in cur.value:
                if _scalar_key(kn) == str(part) or _scalar_key(kn) == part:
                    found = vn
                    break
                # numeric-looking keys
                if str(_scalar_key(kn)) == str(part):
                    found = vn
                    break
            cur = found
        elif isinstance(cur, SequenceNode):
            try:
                cur = cur.value[int(part)]
            except (ValueError, IndexError, TypeError):
                return None
        else:
            return None
    return cur


def mark_line_col(node: Any | None) -> tuple[int, int]:
    if node is None or not hasattr(node, "start_mark"):
        return 1, 1
    return node.start_mark.line + 1, node.start_mark.column + 1


def snippet_around(source_lines: list[str], line: int, context: int = 0) -> list[tuple[int, str]]:
    if not source_lines:
        return []
    idx = max(line - 1, 0)
    start = max(idx - context, 0)
    end = min(idx + context + 1, len(source_lines))
    return [(i + 1, source_lines[i].rstrip("\n")) for i in range(start, end)]


def _is_block_style(style: Any) -> bool:
    return bool(style) and str(style)[0] in ("|", ">")


def _locate_match_on_source(
    source_lines: list[str],
    line: int,
    frag: str,
    fallback_col: int,
) -> tuple[int, int]:
    """Return (col, end_col) 1-based for frag on source line."""
    if not frag or not (1 <= line <= len(source_lines)):
        return fallback_col, fallback_col
    src = source_lines[line - 1]
    idx = src.find(frag)
    if idx < 0:
        probe = frag.lstrip()
        idx = src.find(probe) if probe else -1
        if idx < 0:
            return fallback_col, fallback_col
        return idx + 1, idx + len(probe)
    return idx + 1, idx + len(frag)


def find_in_scalar(
    node: Any,
    pattern: re.Pattern[str],
    source_lines: list[str],
) -> tuple[int, int, int] | None:
    """Locate first regex match inside a scalar node; return (line, col, end_col)."""
    if node is None or not isinstance(node, ScalarNode):
        return None
    text = str(node.value)
    m = pattern.search(text)
    if not m:
        return None
    base_line, base_col = mark_line_col(node)
    style = getattr(node, "style", None)
    prefix = text[: m.start()]
    newlines = prefix.count("\n")
    frag = text[m.start() : m.end()].split("\n", 1)[0]

    if _is_block_style(style):
        # PyYAML marks the `|` / `>` line; block content starts on the next line.
        line = base_line + 1 + newlines
        after = prefix.rsplit("\n", 1)[-1] if "\n" in prefix else ""
        fallback = len(after) + 1
        col, end_col = _locate_match_on_source(source_lines, line, frag, fallback)
        return line, col, end_col

    if newlines == 0:
        col = base_col + m.start()
        end_col = base_col + m.end() - 1
        c2, e2 = _locate_match_on_source(source_lines, base_line, frag, col)
        return base_line, c2, e2

    after = prefix.rsplit("\n", 1)[-1]
    line = base_line + newlines
    fallback = len(after) + 1
    col, end_col = _locate_match_on_source(source_lines, line, frag, fallback)
    return line, col, end_col


def make_finding(
    *,
    rule: str,
    message: str,
    path: str,
    source_lines: list[str],
    root_node: Any,
    node_path: Sequence[Any] | None = None,
    yaml_path: str = "",
    match: re.Pattern[str] | None = None,
    fallback_line: int | None = None,
) -> Finding:
    node = resolve_node(root_node, node_path) if (root_node and node_path is not None) else None
    line, col, end_col = 1, 1, None
    if match and node is not None:
        hit = find_in_scalar(node, match, source_lines)
        if hit:
            line, col, end_col = hit
        else:
            line, col = mark_line_col(node)
    elif node is not None:
        line, col = mark_line_col(node)
    elif fallback_line is not None:
        line = fallback_line
    snip = snippet_around(source_lines, line, context=0)
    return Finding(
        rule=rule,
        message=message,
        path=path,
        line=line,
        col=col,
        end_col=end_col,
        yaml_path=yaml_path,
        snippet_lines=snip,
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _as_mapping(node: Any) -> dict[str, Any]:
    return node if isinstance(node, dict) else {}


def _as_list(node: Any) -> list[Any]:
    if node is None:
        return []
    if isinstance(node, list):
        return node
    return [node]


def env_truthy(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return val == 1
    if isinstance(val, str):
        return val.strip().lower() in ("true", "1", "yes", "on")
    return False


def uses_allowed(uses: str) -> bool:
    if uses.startswith("./") or uses.startswith("docker://"):
        return True
    if USES_SHA_RE.match(uses):
        return True
    if USES_INTERNAL_RE.match(uses):
        return True
    return False


def inputs_in_run(run: str) -> bool:
    return bool(INPUTS_IN_RUN_RE.search(run))


def curl_pipe_shell(run: str) -> bool:
    return bool(CURL_PIPE_RE.search(run))


def python_unbuffered_env(scopes: Iterable[Any]) -> bool:
    for scope in scopes:
        env = _as_mapping(_as_mapping(scope).get("env"))
        if env.get("PYTHONUNBUFFERED"):
            return True
    return False


def _strip_shell_comment(line: str) -> str:
    # shortcut: quote escaped as \\' stays open, upgrade when run blocks use backslash-escaped quotes
    out: list[str] = []
    quote = ""
    for i, ch in enumerate(line):
        if quote:
            out.append(ch)
            if ch == quote and line[i - 1] != "\\":
                quote = ""
            continue
        if ch in "'\"":
            quote = ch
            out.append(ch)
            continue
        if ch == "#":
            break
        out.append(ch)
    return "".join(out)


def _shell_tokens(line: str) -> list[str]:
    return [tok for tok in (part.strip(";&|") for part in _strip_shell_comment(line).split()) if tok]


def _is_bash_shell(step: dict[str, Any]) -> bool:
    """True when step uses bash (explicitly or via default runner shell)."""
    shell = step.get("shell")
    if shell is None:
        return True
    if not isinstance(shell, str):
        return False
    base = shell.strip().split()[0].lower()
    return base in {"bash", "/bin/bash", "/usr/bin/bash"}


def bash_has_pipefail(run: str) -> bool:
    """True when `set` flags in run enable -e, -u, and pipefail across one or more lines."""
    has_e = has_u = has_pipefail = False
    for raw in run.splitlines():
        tokens = _shell_tokens(raw)
        for i, tok in enumerate(tokens):
            if tok != "set":
                continue
            j = i + 1
            while j < len(tokens):
                flag = tokens[j]
                if flag in {"&&", "||"} or not flag.startswith("-"):
                    break
                nxt = tokens[j + 1] if j + 1 < len(tokens) else ""
                if flag == "-o":
                    if nxt == "pipefail":
                        has_pipefail = True
                        j += 2
                        continue
                    j += 1
                    continue
                if flag.startswith("--"):
                    j += 1
                    continue
                cluster = flag[1:]
                if "e" in cluster:
                    has_e = True
                if "u" in cluster:
                    has_u = True
                if "o" in cluster and nxt == "pipefail":
                    has_pipefail = True
                    j += 2
                    continue
                j += 1
            if has_e and has_u and has_pipefail:
                return True
    return False


def python_cli_unbuffered(run: str) -> bool:
    """True when a python invocation passes -u, including short clusters (-Bu)."""
    for raw in run.splitlines():
        tokens = _shell_tokens(raw)
        i = 0
        while i < len(tokens):
            if not PYTHON_BIN_RE.fullmatch(tokens[i]):
                i += 1
                continue
            i += 1
            while i < len(tokens) and tokens[i].startswith("-") and tokens[i] != "-":
                arg = tokens[i]
                if arg == "--":
                    break
                if not arg.startswith("--"):
                    flags = arg[1:].split("=", 1)[0]
                    if flags.isalpha() and "u" in flags:
                        return True
                i += 1
    return False


def triggers_pull_request_target(on_block: Any) -> bool:
    if isinstance(on_block, str):
        return on_block == "pull_request_target"
    if isinstance(on_block, list):
        return any(item == "pull_request_target" for item in on_block)
    if isinstance(on_block, dict):
        return "pull_request_target" in on_block
    return False


def job_uses_oidc(job_m: dict[str, Any]) -> bool:
    for step in _as_list(job_m.get("steps")):
        if not isinstance(step, dict):
            continue
        uses = step.get("uses")
        if isinstance(uses, str) and OIDC_ACTION_RE.search(uses):
            return True
    return False


def skip_ids_from_env(env: Any) -> set[str]:
    env_m = _as_mapping(env)
    raw = env_m.get("GHA_SKIP_POLICY", "")
    if not isinstance(raw, str) or not raw.strip():
        return set()
    return {part.strip() for part in raw.split(",") if part.strip()}


def policy_skipped(check_id: str, scopes: Iterable[Any]) -> bool:
    wanted = {check_id}
    if check_id in SKIP_PAIR:
        wanted.add(SKIP_PAIR[check_id])
    for scope in scopes:
        ids = skip_ids_from_env(_as_mapping(scope).get("env"))
        if ids & wanted:
            return True
    return False


def policy_active(check_id: str, scopes: Iterable[Any]) -> bool:
    return not policy_skipped(check_id, scopes)


def skip_reason_missing(env_block: Any) -> bool:
    env_m = _as_mapping(env_block)
    raw = env_m.get("GHA_SKIP_POLICY", "")
    if not isinstance(raw, str) or not raw.strip():
        return False
    reason = env_m.get("GHA_SKIP_REASON", "")
    if not isinstance(reason, str):
        return True
    return reason.strip() == ""


def permissions_is_write_all(perms: Any) -> bool:
    if perms == "write-all":
        return True
    if isinstance(perms, dict):
        return any(v == "write-all" for v in perms.values())
    return False


def is_gha_path(path: str | Path) -> bool:
    p = str(path).replace("\\", "/")
    lower = p.lower()
    if not lower.endswith(GHA_SUFFIXES):
        return False
    name = Path(p).name.lower()
    if name in {"action.yml", "action.yaml", "workflow.yml", "workflow.yaml"}:
        return True
    return any(hint in lower for hint in GHA_PATH_HINTS)


def is_workflow(doc: dict[str, Any]) -> bool:
    return "jobs" in doc


def is_composite(doc: dict[str, Any]) -> bool:
    return str(_as_mapping(doc.get("runs")).get("using", "")).lower() == "composite"


def workflow_steps(doc: dict[str, Any]) -> Iterable[tuple[str, int, dict[str, Any], dict[str, Any]]]:
    """Yield (job_name, step_index, step, job)."""
    for job_name, job in _as_mapping(doc.get("jobs")).items():
        job_m = _as_mapping(job)
        for idx, step in enumerate(_as_list(job_m.get("steps"))):
            if isinstance(step, dict):
                yield str(job_name), idx, step, job_m


def composite_steps(doc: dict[str, Any]) -> Iterable[tuple[int, dict[str, Any]]]:
    runs = _as_mapping(doc.get("runs"))
    if str(runs.get("using", "")).lower() != "composite":
        return
    for idx, step in enumerate(_as_list(runs.get("steps"))):
        if isinstance(step, dict):
            yield idx, step


# ---------------------------------------------------------------------------
# Policy checks
# ---------------------------------------------------------------------------


def check_skip_meta(
    *,
    path: str,
    source_lines: list[str],
    root_node: Any,
    env: Any,
    node_path: list[Any],
    yaml_path: str,
    findings: list[Finding],
) -> None:
    if skip_reason_missing(env):
        findings.append(
            make_finding(
                rule="GHA_RULE_21",
                message="must define GHA_SKIP_REASON when GHA_SKIP_POLICY is set",
                path=path,
                source_lines=source_lines,
                root_node=root_node,
                node_path=node_path + ["env", "GHA_SKIP_POLICY"],
                yaml_path=yaml_path,
            )
        )


def check_uses_policy(
    *,
    uses: str,
    path: str,
    source_lines: list[str],
    root_node: Any,
    node_path: list[Any],
    yaml_path: str,
    scopes: list[Any],
    findings: list[Finding],
    context_label: str,
) -> None:
    """Validate action or reusable-workflow `uses:` against GHA_RULE_12 / GHA_RULE_13."""
    if not uses:
        return
    if uses.startswith("../") and policy_active("GHA_RULE_13", scopes):
        findings.append(
            make_finding(
                rule="GHA_RULE_13",
                message=f"{context_label} uses {uses} must not use ../ local action refs",
                path=path,
                source_lines=source_lines,
                root_node=root_node,
                node_path=node_path + ["uses"],
                yaml_path=f"{yaml_path}.uses",
            )
        )
    elif not uses_allowed(uses) and policy_active("GHA_RULE_12", scopes):
        findings.append(
            make_finding(
                rule="GHA_RULE_12",
                message=(
                    f"{context_label} uses {uses} must use SHA, ./, docker://, "
                    "or internal /actions/ tag"
                ),
                path=path,
                source_lines=source_lines,
                root_node=root_node,
                node_path=node_path + ["uses"],
                yaml_path=f"{yaml_path}.uses",
            )
        )


def check_step_policies(
    *,
    path: str,
    source_lines: list[str],
    root_node: Any,
    step: dict[str, Any],
    step_node_path: list[Any],
    yaml_path: str,
    scopes: list[Any],
    findings: list[Finding],
    context_label: str,
) -> None:
    env = _as_mapping(step.get("env"))
    run = step.get("run") if isinstance(step.get("run"), str) else ""
    uses = step.get("uses") if isinstance(step.get("uses"), str) else ""

    check_skip_meta(
        path=path,
        source_lines=source_lines,
        root_node=root_node,
        env=env,
        node_path=step_node_path,
        yaml_path=f"{yaml_path}/env",
        findings=findings,
    )

    if env_truthy(env.get("ACTIONS_ALLOW_UNSECURE_COMMANDS")) and policy_active(
        "GHA_RULE_17", scopes
    ):
        findings.append(
            make_finding(
                rule="GHA_RULE_17",
                message=f"{context_label} must not set ACTIONS_ALLOW_UNSECURE_COMMANDS",
                path=path,
                source_lines=source_lines,
                root_node=root_node,
                node_path=step_node_path + ["env", "ACTIONS_ALLOW_UNSECURE_COMMANDS"],
                yaml_path=f"{yaml_path}/env",
            )
        )

    if run:
        run_code = "\n".join(_strip_shell_comment(line) for line in run.splitlines())

        if policy_active("GHA_RULE_18", scopes):
            for pat in SHELL_INJECTION_PATTERNS:
                if pat.search(run):
                    findings.append(
                        make_finding(
                            rule="GHA_RULE_18",
                            message=f"{context_label} run block may be vulnerable to shell injection",
                            path=path,
                            source_lines=source_lines,
                            root_node=root_node,
                            node_path=step_node_path + ["run"],
                            yaml_path=f"{yaml_path}.run",
                            match=pat,
                        )
                    )
                    break

        if policy_active("GHA_RULE_19", scopes):
            for line in run.split("\n"):
                code = _strip_shell_comment(line)
                if HTTP_CLIENT_RE.search(code) and SECRET_USE_RE.search(code):
                    findings.append(
                        make_finding(
                            rule="GHA_RULE_19",
                            message=(
                                f"{context_label} must not pass secrets to curl/wget "
                                "on the same run line"
                            ),
                            path=path,
                            source_lines=source_lines,
                            root_node=root_node,
                            node_path=step_node_path + ["run"],
                            yaml_path=f"{yaml_path}.run",
                            match=HTTP_CLIENT_RE,
                        )
                    )
                    break

        if policy_active("GHA_RULE_20", scopes) and NETCAT_RE.search(run_code):
            findings.append(
                make_finding(
                    rule="GHA_RULE_20",
                    message=f"{context_label} suspicious netcat with IP in run block",
                    path=path,
                    source_lines=source_lines,
                    root_node=root_node,
                    node_path=step_node_path + ["run"],
                    yaml_path=f"{yaml_path}.run",
                    match=NETCAT_RE,
                )
            )

        if (
            _is_bash_shell(step)
            and policy_active("GHA_RULE_9", scopes)
            and not bash_has_pipefail(run)
        ):
            findings.append(
                make_finding(
                    rule="GHA_RULE_9",
                    message=f"{context_label} run block must include set -euo pipefail",
                    path=path,
                    source_lines=source_lines,
                    root_node=root_node,
                    node_path=step_node_path + ["run"],
                    yaml_path=f"{yaml_path}.run",
                )
            )

        if policy_active("GHA_RULE_10", scopes) and XTRACE_RE.search(run_code):
            findings.append(
                make_finding(
                    rule="GHA_RULE_10",
                    message=f"{context_label} run block must not enable xtrace",
                    path=path,
                    source_lines=source_lines,
                    root_node=root_node,
                    node_path=step_node_path + ["run"],
                    yaml_path=f"{yaml_path}.run",
                    match=XTRACE_RE,
                )
            )

        if (
            policy_active("GHA_RULE_11", scopes)
            and PYTHON_RE.search(run_code)
            and not python_cli_unbuffered(run)
            and not python_unbuffered_env(scopes)
        ):
            findings.append(
                make_finding(
                    rule="GHA_RULE_11",
                    message=f"{context_label} python invocation must use -u or PYTHONUNBUFFERED",
                    path=path,
                    source_lines=source_lines,
                    root_node=root_node,
                    node_path=step_node_path + ["run"],
                    yaml_path=f"{yaml_path}.run",
                    match=PYTHON_RE,
                )
            )

        if policy_active("GHA_RULE_14", scopes) and inputs_in_run(run):
            findings.append(
                make_finding(
                    rule="GHA_RULE_14",
                    message=f"{context_label} must map inputs to env, not interpolate in run",
                    path=path,
                    source_lines=source_lines,
                    root_node=root_node,
                    node_path=step_node_path + ["run"],
                    yaml_path=f"{yaml_path}.run",
                    match=INPUTS_IN_RUN_RE,
                )
            )

        if policy_active("GHA_RULE_16", scopes) and curl_pipe_shell(run_code):
            findings.append(
                make_finding(
                    rule="GHA_RULE_16",
                    message=f"{context_label} must not pipe curl/wget into shell",
                    path=path,
                    source_lines=source_lines,
                    root_node=root_node,
                    node_path=step_node_path + ["run"],
                    yaml_path=f"{yaml_path}.run",
                    match=CURL_PIPE_RE,
                )
            )

    check_uses_policy(
        uses=uses,
        path=path,
        source_lines=source_lines,
        root_node=root_node,
        node_path=step_node_path,
        yaml_path=yaml_path,
        scopes=scopes,
        findings=findings,
        context_label=context_label,
    )

    if policy_active("GHA_RULE_15", scopes):
        for key in FORBIDDEN_ENV_KEYS:
            if key in env and env[key] not in (None, ""):
                findings.append(
                    make_finding(
                        rule="GHA_RULE_15",
                        message=f"{context_label} must not set static credential env {key}",
                        path=path,
                        source_lines=source_lines,
                        root_node=root_node,
                        node_path=step_node_path + ["env", key],
                        yaml_path=f"{yaml_path}/env",
                    )
                )


def check_workflow(
    doc: dict[str, Any],
    path: str,
    source_lines: list[str],
    root_node: Any,
) -> list[Finding]:
    findings: list[Finding] = []
    scopes_wf = [doc]

    check_skip_meta(
        path=path,
        source_lines=source_lines,
        root_node=root_node,
        env=doc.get("env"),
        node_path=[],
        yaml_path="env",
        findings=findings,
    )

    if permissions_is_write_all(doc.get("permissions")) and policy_active(
        "GHA_RULE_4", scopes_wf
    ):
        findings.append(
            make_finding(
                rule="GHA_RULE_4",
                message="top-level permissions must not be write-all",
                path=path,
                source_lines=source_lines,
                root_node=root_node,
                node_path=["permissions"],
                yaml_path="permissions",
            )
        )

    perms = doc.get("permissions")
    if "permissions" not in doc and policy_active("GHA_RULE_1", scopes_wf):
        findings.append(
            make_finding(
                rule="GHA_RULE_1",
                message="workflow must declare explicit top-level permissions",
                path=path,
                source_lines=source_lines,
                root_node=root_node,
                node_path=[],
                yaml_path="permissions",
                fallback_line=1,
            )
        )
    elif isinstance(perms, dict) and policy_active("GHA_RULE_1", scopes_wf):
        for key, val in perms.items():
            if val == "write":
                findings.append(
                    make_finding(
                        rule="GHA_RULE_1",
                        message=f"workflow permissions.{key} must not be write",
                        path=path,
                        source_lines=source_lines,
                        root_node=root_node,
                        node_path=["permissions", key],
                        yaml_path=f"permissions.{key}",
                    )
                )

    # GHA_RULE_8 — trigger keys only, not branch-filter strings
    on_block = doc.get("on", doc.get(True))
    if triggers_pull_request_target(on_block) and policy_active("GHA_RULE_8", scopes_wf):
        findings.append(
            make_finding(
                rule="GHA_RULE_8",
                message="pull_request_target trigger is prohibited",
                path=path,
                source_lines=source_lines,
                root_node=root_node,
                node_path=["on"],
                yaml_path="on",
            )
        )

    jobs = _as_mapping(doc.get("jobs"))
    for job_name, job in jobs.items():
        job_m = _as_mapping(job)
        scopes_job = [doc, job_m]
        jpath = ["jobs", job_name]
        jyaml = f"jobs.{job_name}"

        check_skip_meta(
            path=path,
            source_lines=source_lines,
            root_node=root_node,
            env=job_m.get("env"),
            node_path=jpath,
            yaml_path=f"{jyaml}/env",
            findings=findings,
        )

        # GHA_RULE_24
        if "timeout-minutes" not in job_m and policy_active(
            "GHA_RULE_24", scopes_job
        ):
            findings.append(
                make_finding(
                    rule="GHA_RULE_24",
                    message=f"job {job_name} must declare timeout-minutes",
                    path=path,
                    source_lines=source_lines,
                    root_node=root_node,
                    node_path=jpath,
                    yaml_path=f"{jyaml}.timeout-minutes",
                )
            )

        # GHA_RULE_2
        if "permissions" not in job_m and policy_active("GHA_RULE_2", scopes_job):
            findings.append(
                make_finding(
                    rule="GHA_RULE_2",
                    message=f"job {job_name} must declare explicit permissions",
                    path=path,
                    source_lines=source_lines,
                    root_node=root_node,
                    node_path=jpath,
                    yaml_path=f"{jyaml}.permissions",
                )
            )
        else:
            jp = job_m.get("permissions")
            if jp == "write-all" and policy_active("GHA_RULE_3", scopes_job):
                findings.append(
                    make_finding(
                        rule="GHA_RULE_3",
                        message=f"job {job_name} permissions must not be write-all",
                        path=path,
                        source_lines=source_lines,
                        root_node=root_node,
                        node_path=jpath + ["permissions"],
                        yaml_path=f"{jyaml}.permissions",
                    )
                )
            elif isinstance(jp, dict):
                for scope, val in jp.items():
                    if val == "write-all" and policy_active("GHA_RULE_3", scopes_job):
                        findings.append(
                            make_finding(
                                rule="GHA_RULE_3",
                                message=(
                                    f"job {job_name} permissions.{scope} "
                                    "must not be write-all"
                                ),
                                path=path,
                                source_lines=source_lines,
                                root_node=root_node,
                                node_path=jpath + ["permissions", scope],
                                yaml_path=f"{jyaml}.permissions.{scope}",
                            )
                        )

            # GHA_RULE_5
            jp_m = _as_mapping(jp)
            if (
                jp_m.get("contents") == "write"
                and "environment" not in job_m
                and policy_active("GHA_RULE_5", scopes_job)
            ):
                findings.append(
                    make_finding(
                        rule="GHA_RULE_5",
                        message=f"job {job_name} with contents:write must declare environment",
                        path=path,
                        source_lines=source_lines,
                        root_node=root_node,
                        node_path=jpath + ["permissions", "contents"],
                        yaml_path=jyaml,
                    )
                )

        # GHA_RULE_6 — uses: only, not step names
        if job_uses_oidc(job_m):
            jp_m = _as_mapping(job_m.get("permissions"))
            if jp_m.get("id-token") != "write" and policy_active(
                "GHA_RULE_6", scopes_job
            ):
                findings.append(
                    make_finding(
                        rule="GHA_RULE_6",
                        message=(
                            f"job {job_name} using cloud OIDC action requires "
                            "permissions.id-token: write"
                        ),
                        path=path,
                        source_lines=source_lines,
                        root_node=root_node,
                        node_path=jpath + ["permissions"],
                        yaml_path=f"{jyaml}.permissions",
                    )
                )

        # GHA_RULE_7
        if job_m.get("runs-on") == "self-hosted" and policy_active(
            "GHA_RULE_7", scopes_job
        ):
            findings.append(
                make_finding(
                    rule="GHA_RULE_7",
                    message=f"job {job_name} must not use bare self-hosted runner",
                    path=path,
                    source_lines=source_lines,
                    root_node=root_node,
                    node_path=jpath + ["runs-on"],
                    yaml_path=f"{jyaml}.runs-on",
                )
            )

        # GHA_RULE_12 / GHA_RULE_13 on reusable workflow calls (jobs.<id>.uses)
        job_uses = job_m.get("uses")
        if isinstance(job_uses, str):
            check_uses_policy(
                uses=job_uses,
                path=path,
                source_lines=source_lines,
                root_node=root_node,
                node_path=jpath,
                yaml_path=jyaml,
                scopes=scopes_job,
                findings=findings,
                context_label=f"job {job_name}",
            )

        # GHA_RULE_17 on job env
        job_env = _as_mapping(job_m.get("env"))
        if env_truthy(job_env.get("ACTIONS_ALLOW_UNSECURE_COMMANDS")) and policy_active(
            "GHA_RULE_17", scopes_job
        ):
            findings.append(
                make_finding(
                    rule="GHA_RULE_17",
                    message=f"job {job_name} must not set ACTIONS_ALLOW_UNSECURE_COMMANDS",
                    path=path,
                    source_lines=source_lines,
                    root_node=root_node,
                    node_path=jpath + ["env", "ACTIONS_ALLOW_UNSECURE_COMMANDS"],
                    yaml_path=f"{jyaml}/env",
                )
            )

    for job_name, idx, step, job_m in workflow_steps(doc):
        scopes = [doc, job_m, step]
        spath = ["jobs", job_name, "steps", idx]
        syaml = f"jobs.{job_name}.steps[{idx}]"
        check_step_policies(
            path=path,
            source_lines=source_lines,
            root_node=root_node,
            step=step,
            step_node_path=spath,
            yaml_path=syaml,
            scopes=scopes,
            findings=findings,
            context_label=f"job {job_name}",
        )

    return findings


def check_composite(
    doc: dict[str, Any],
    path: str,
    source_lines: list[str],
    root_node: Any,
) -> list[Finding]:
    findings: list[Finding] = []
    check_skip_meta(
        path=path,
        source_lines=source_lines,
        root_node=root_node,
        env=doc.get("env"),
        node_path=[],
        yaml_path="env",
        findings=findings,
    )
    for idx, step in composite_steps(doc):
        scopes = [doc, step]
        spath = ["runs", "steps", idx]
        syaml = f"runs.steps[{idx}]"
        check_step_policies(
            path=path,
            source_lines=source_lines,
            root_node=root_node,
            step=step,
            step_node_path=spath,
            yaml_path=syaml,
            scopes=scopes,
            findings=findings,
            context_label="composite",
        )
    return findings


def check_document(
    doc: Any,
    path: str,
    source_lines: list[str],
    root_node: Any,
) -> list[Finding]:
    root = _as_mapping(doc)
    if not root:
        return []
    if is_workflow(root):
        return check_workflow(root, path, source_lines, root_node)
    if is_composite(root):
        return check_composite(root, path, source_lines, root_node)
    # Fallback: treat as workflow-like if it has steps under jobs, else composite-like.
    return []


def merge_key_findings(
    path: str,
    source_lines: list[str],
    marks: list[tuple[int, int]],
) -> list[Finding]:
    """GHA_RULE_23 — GitHub Actions rejects YAML merge keys."""
    return [
        Finding(
            rule="GHA_RULE_23",
            message=(
                "YAML merge keys (`<<:`) are not supported by GitHub Actions; "
                "reuse with anchors (`&name` / `*name`) or duplicate the mapping"
            ),
            path=path,
            line=line,
            col=col,
            snippet_lines=snippet_around(source_lines, line),
        )
        for line, col in marks
    ]


def check_file(path: str | Path) -> list[Finding]:
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    source_lines = text.splitlines()
    try:
        doc, root_node, merge_marks = load_yaml_doc(text)
    except Exception as exc:  # noqa: BLE001
        if yaml is None or not isinstance(exc, yaml.YAMLError):
            raise
        return [
            Finding(
                rule="GHA_RULE_22",
                message=f"YAML parse error: {exc}",
                path=str(p),
                line=1,
                col=1,
                snippet_lines=snippet_around(source_lines, 1),
            )
        ]
    findings = merge_key_findings(str(p), source_lines, merge_marks)
    if doc is None:
        return findings
    findings.extend(check_document(doc, str(p), source_lines, root_node))
    return findings


def format_report(findings: list[Finding]) -> str:
    if not findings:
        return "GitHub Actions check: OK (no violations)."
    body = "\n\n".join(f.format() for f in findings)
    tips = "\n".join(
        [
            "Remediation:",
            "- Declare top-level + per-job permissions (never write-all).",
            "- Include `set -euo pipefail` in bash run blocks; map `${{ }}` via env.",
            "- Pin third-party uses to a 40-char SHA (or ./ / docker:// / internal /actions/ tag).",
            "- No pull_request_target, bare self-hosted, remote-fetch piped to a shell, or static cloud creds.",
            "- Prefer YAML anchors (`&` / `*`); never merge keys (`<<:`) — GitHub Actions does not support them.",
            "- Run actionlint on workflows; Bandit on Python scripts; ShellCheck on shell scripts.",
        ]
    )
    return (
        f"GitHub Actions check found {len(findings)} violation(s):\n\n"
        f"{body}\n\n{tips}"
    )


def _path_from_hook_payload(data: dict[str, Any]) -> str | None:
    """Resolve edited path from Cursor or Copilot hook JSON."""
    for key in ("file_path", "filePath", "path"):
        if data.get(key):
            return str(data[key])
    for blob_key in ("tool_input", "toolInput", "tool_args", "toolArgs", "toolArgsJson"):
        blob = data.get(blob_key)
        if isinstance(blob, str):
            try:
                blob = json.loads(blob)
            except json.JSONDecodeError:
                blob = None
        if isinstance(blob, dict):
            for key in ("path", "file_path", "filePath", "target_file", "file"):
                if blob.get(key):
                    return str(blob[key])
    return None


def run_hook(data: dict[str, Any]) -> int:
    if yaml is None:
        print("{}")
        return 0
    path = _path_from_hook_payload(data)
    if not path or not is_gha_path(path) or not Path(path).is_file():
        print("{}")
        return 0
    findings = check_file(path)
    if not findings:
        print("{}")
        return 0
    report = format_report(findings)
    if data.get("hook_event_name") == "PostToolUse":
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
    else:
        print(json.dumps({"additional_context": report}))
    return 0


def run_cli(paths: list[str]) -> int:
    if yaml is None:
        print("error: PyYAML is required: pip install pyyaml", file=sys.stderr)
        return 2
    all_findings: list[Finding] = []
    for path in paths:
        if not Path(path).is_file():
            print(f"error: not a file: {path}", file=sys.stderr)
            return 2
        all_findings.extend(check_file(path))
    print(format_report(all_findings))
    return 1 if all_findings else 0


def _rules_for(text: str) -> set[str]:
    import tempfile

    with tempfile.NamedTemporaryFile("w", suffix=".yml", delete=False, encoding="utf-8") as fh:
        fh.write(text)
        name = fh.name
    try:
        return {item.rule for item in check_file(name)}
    finally:
        Path(name).unlink(missing_ok=True)


def _self_check() -> None:
    assert python_cli_unbuffered("python3 -u script.py")
    assert python_cli_unbuffered("python3 -Bu script.py")
    assert python_cli_unbuffered("python3 -B -u script.py")
    assert not python_cli_unbuffered("python3 -m pip install --user bandit")
    assert not python_cli_unbuffered("# python3 -u script.py")
    assert bash_has_pipefail("set -euo pipefail\necho ok")
    assert bash_has_pipefail("set -e -u -o pipefail")
    assert bash_has_pipefail("set -uo pipefail -e")
    assert bash_has_pipefail("set -eu\nset -o pipefail\necho ok")
    assert not bash_has_pipefail("set -eu")
    assert not bash_has_pipefail("# set -euo pipefail")
    assert env_truthy("TRUE")
    assert env_truthy("yes")
    assert not env_truthy("false")
    assert triggers_pull_request_target({"pull_request_target": {}})
    assert triggers_pull_request_target(["pull_request_target"])
    assert triggers_pull_request_target("pull_request_target")
    assert not triggers_pull_request_target({"pull_request": {"branches": ["pull_request_target"]}})
    assert SECRET_USE_RE.search("${{ secrets.TOKEN }}")
    assert SECRET_USE_RE.search("$SECRET")
    assert SECRET_USE_RE.search("${MY_SECRET}")
    assert not SECRET_USE_RE.search("secretary")
    assert not SECRET_USE_RE.search("secret_name")
    if yaml is None:
        raise RuntimeError("PyYAML is required to run full --self-check")

    job = """
    runs-on: ubuntu-latest
    timeout-minutes: 10
    permissions:
      contents: read
    steps:
      - shell: bash
        run: |
          set -euo pipefail
          echo ok
"""
    clean = f"name: t\npermissions:\n  contents: read\non: push\njobs:\n  main:\n{job}"
    assert not _rules_for(clean)
    empty = f"name: t\npermissions: {{}}\non: push\njobs:\n  main:\n{job}"
    read_all = f"name: t\npermissions: read-all\non: push\njobs:\n  main:\n{job}"
    assert "GHA_RULE_1" not in _rules_for(empty)
    assert "GHA_RULE_1" not in _rules_for(read_all)
    assert "GHA_RULE_1" in _rules_for(clean.replace("contents: read", "issues: write", 1))
    top_write_all = clean.replace("permissions:\n  contents: read", "permissions: write-all", 1)
    assert "GHA_RULE_4" in _rules_for(top_write_all)
    assert "GHA_RULE_3" not in _rules_for(top_write_all)
    top_scope = clean.replace("contents: read", "contents: write-all", 1)
    assert "GHA_RULE_4" in _rules_for(top_scope)
    assert "GHA_RULE_3" not in _rules_for(top_scope)
    job_write_all = clean.replace(
        "    permissions:\n      contents: read",
        "    permissions: write-all",
        1,
    )
    assert "GHA_RULE_3" in _rules_for(job_write_all)
    assert "GHA_RULE_23" not in _rules_for(clean.replace("name: t", "name: t\n# never <<: merge", 1))
    merged = """
name: t
permissions: &p
  contents: read
on: push
jobs:
  main:
    permissions:
      <<: *p
    runs-on: ubuntu-latest
    steps:
      - run: |
          set -euo pipefail
          echo '<<:'
"""
    assert "GHA_RULE_23" in _rules_for(merged)
    assert "GHA_RULE_8" not in _rules_for(
        clean.replace(
            "on: push",
            "on:\n  pull_request:\n    branches: [pull_request_target]",
            1,
        )
    )
    assert "GHA_RULE_8" in _rules_for(clean.replace("on: push", "on: pull_request_target", 1))
    named = clean.replace(
        "echo ok",
        "echo ok\n      - name: Do not use configure-aws-credentials\n        run: echo named",
        1,
    )
    # second step lacks pipefail; rule 6 must still be absent
    assert "GHA_RULE_6" not in _rules_for(named)
    oidc = clean.replace(
        "echo ok",
        "echo ok\n      - uses: aws-actions/configure-aws-credentials@0123456789abcdef0123456789abcdef01234567",
        1,
    )
    assert "GHA_RULE_6" in _rules_for(oidc)
    no_timeout = clean.replace("    timeout-minutes: 10\n", "", 1)
    assert "GHA_RULE_24" in _rules_for(no_timeout)
    commented = clean.replace("echo ok", "# fetch the endpoint using the secret token\n          echo ok", 1)
    assert "GHA_RULE_19" not in _rules_for(commented)
    leaked = clean.replace("echo ok", 'wget -q -O- --header="Authorization: Bearer ${{ secrets.TOKEN }}" https://example', 1)
    assert "GHA_RULE_19" in _rules_for(leaked)
    buffered = clean.replace("echo ok", "python3 -m pip install --user bandit", 1)
    assert "GHA_RULE_11" in _rules_for(buffered)
    cluster = clean.replace("echo ok", "python3 -Bu script.py", 1)
    assert "GHA_RULE_11" not in _rules_for(cluster)
    job_env = clean.replace(
        "    permissions:\n      contents: read\n    steps:",
        "    permissions:\n      contents: read\n    env:\n      PYTHONUNBUFFERED: \"1\"\n    steps:",
        1,
    ).replace("echo ok", "python3 script.py", 1)
    assert "GHA_RULE_11" not in _rules_for(job_env)
    loose = clean.replace("set -euo pipefail", "set -e -u -o pipefail", 1)
    assert "GHA_RULE_9" not in _rules_for(loose)
    split_set = clean.replace("set -euo pipefail", "set -eu\n          set -o pipefail", 1)
    assert "GHA_RULE_9" not in _rules_for(split_set)
    py_shell = clean.replace("shell: bash", "shell: python", 1).replace("set -euo pipefail\n          echo ok", "print('ok')", 1)
    assert "GHA_RULE_9" not in _rules_for(py_shell)
    comment_noise = clean.replace(
        "echo ok",
        "# set -x\n          # fetch https://example then pipe to shell\n          # nc 1.2.3.4 443\n          echo ok",
        1,
    )
    assert not (_rules_for(comment_noise) & {"GHA_RULE_10", "GHA_RULE_16", "GHA_RULE_20"})
    reusable_unpinned = (
        "name: t\npermissions:\n  contents: read\non: push\njobs:\n"
        "  call:\n    timeout-minutes: 10\n    permissions:\n      contents: read\n"
        "    uses: org/repo/.github/workflows/ci.yml@main\n"
    )
    assert "GHA_RULE_12" in _rules_for(reusable_unpinned)
    reusable_pinned = reusable_unpinned.replace("@main", "@0123456789abcdef0123456789abcdef01234567", 1)
    assert not _rules_for(reusable_pinned)
    unsecure_upper = clean.replace(
        "    steps:",
        "    env:\n      ACTIONS_ALLOW_UNSECURE_COMMANDS: \"TRUE\"\n    steps:",
        1,
    )
    assert "GHA_RULE_17" in _rules_for(unsecure_upper)


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args == ["--self-check"]:
        _self_check()
        print("self-check OK")
        return 0
    if args:
        return run_cli(args)
    raw = sys.stdin.read()
    if not raw.strip():
        print(
            "usage: check_gh_actions.py <file.yml> [...]  OR pipe Cursor/Copilot hook JSON on stdin",
            file=sys.stderr,
        )
        return 2
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        print("error: expected JSON hook payload on stdin", file=sys.stderr)
        return 2
    if not isinstance(data, dict):
        print("error: hook payload must be a JSON object", file=sys.stderr)
        return 2
    return run_hook(data)


if __name__ == "__main__":
    raise SystemExit(main())
