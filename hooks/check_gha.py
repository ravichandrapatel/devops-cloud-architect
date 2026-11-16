#!/usr/bin/env python3
"""GitHub Actions secure-authoring checker.

CLI:
  python3 check_gha.py path/to/workflow.yml [more.yml ...]

Cursor hook (afterFileEdit / postToolUse):
  Reads JSON on stdin; prints findings as additional_context when YAML fails checks.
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

WRITE_PERMISSION_KEYS = (
    "contents",
    "packages",
    "id-token",
    "security-events",
    "deployments",
)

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
PIPEFAIL_RE = re.compile(r"set\s+-euo\s+pipefail")
XTRACE_RE = re.compile(r"(set\s+-x|set\s+-o\s+xtrace|\bxtrace\b)")
PYTHON_RE = re.compile(r"\bpython3?\b")
PYTHON_U_RE = re.compile(r"\bpython3?\s+(-\S+\s+)*-u\b")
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

# GitHub Actions YAML does not support merge keys (`<<:`).
MERGE_KEY_RE = re.compile(r"(^|\s)<<\s*:")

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


def load_yaml_doc(text: str) -> tuple[Any, Any]:
    """Return (data, root_node) with line marks on the node tree."""
    if yaml is None:
        raise RuntimeError("PyYAML is required: pip install pyyaml")
    loader = _gha_loader()(text)
    try:
        root = loader.get_single_node()
        data = loader.construct_document(root) if root is not None else None
        return data, root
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
    return val is True or val in ("true", "True", "1")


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


def python_unbuffered_env(step: dict[str, Any]) -> bool:
    env = _as_mapping(step.get("env"))
    return bool(env.get("PYTHONUNBUFFERED"))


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
                if "curl" in line and "secret" in line.lower():
                    findings.append(
                        make_finding(
                            rule="GHA_RULE_19",
                            message=f"{context_label} suspicious curl with secrets in run block",
                            path=path,
                            source_lines=source_lines,
                            root_node=root_node,
                            node_path=step_node_path + ["run"],
                            yaml_path=f"{yaml_path}.run",
                            match=re.compile(re.escape(line.strip()[:80]) or "curl"),
                        )
                    )
                    break

        if policy_active("GHA_RULE_20", scopes) and NETCAT_RE.search(run):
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

        if policy_active("GHA_RULE_9", scopes) and not PIPEFAIL_RE.search(run):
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

        if policy_active("GHA_RULE_10", scopes) and XTRACE_RE.search(run):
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
            and PYTHON_RE.search(run)
            and not PYTHON_U_RE.search(run)
            and not python_unbuffered_env(step)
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

        if policy_active("GHA_RULE_16", scopes) and curl_pipe_shell(run):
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

    if uses:
        if uses.startswith("../") and policy_active("GHA_RULE_13", scopes):
            findings.append(
                make_finding(
                    rule="GHA_RULE_13",
                    message=f"{context_label} uses {uses} must not use ../ local action refs",
                    path=path,
                    source_lines=source_lines,
                    root_node=root_node,
                    node_path=step_node_path + ["uses"],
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
                    node_path=step_node_path + ["uses"],
                    yaml_path=f"{yaml_path}.uses",
                )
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
    if perms == "write-all" and policy_active("GHA_RULE_3", scopes_wf):
        findings.append(
            make_finding(
                rule="GHA_RULE_3",
                message="top-level permissions must not be write-all",
                path=path,
                source_lines=source_lines,
                root_node=root_node,
                node_path=["permissions"],
                yaml_path="permissions",
            )
        )
    elif isinstance(perms, dict):
        for scope, val in perms.items():
            if val == "write-all" and policy_active("GHA_RULE_3", scopes_wf):
                findings.append(
                    make_finding(
                        rule="GHA_RULE_3",
                        message=f"top-level permissions.{scope} must not be write-all",
                        path=path,
                        source_lines=source_lines,
                        root_node=root_node,
                        node_path=["permissions", scope],
                        yaml_path=f"permissions.{scope}",
                    )
                )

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
        for key in WRITE_PERMISSION_KEYS:
            if perms.get(key) == "write":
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

    # GHA_RULE_8
    on_block = doc.get("on", doc.get(True))
    on_blob = json.dumps(on_block) if on_block is not None else ""
    if "pull_request_target" in on_blob and policy_active("GHA_RULE_8", scopes_wf):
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

        # GHA_RULE_6
        steps_blob = json.dumps(job_m.get("steps", []))
        if OIDC_ACTION_RE.search(steps_blob):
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


def find_merge_key_findings(path: str, source_lines: list[str]) -> list[Finding]:
    """GHA_RULE_23 — GitHub Actions rejects YAML merge keys."""
    findings: list[Finding] = []
    for i, line in enumerate(source_lines, start=1):
        m = MERGE_KEY_RE.search(line)
        if not m:
            continue
        col = m.start() + (1 if m.group(1) == "" else len(m.group(1)) + 1)
        # Point at `<<`
        lt = line.find("<<", m.start())
        if lt >= 0:
            col = lt + 1
        findings.append(
            Finding(
                rule="GHA_RULE_23",
                message=(
                    "YAML merge keys (`<<:`) are not supported by GitHub Actions; "
                    "reuse with anchors (`&name` / `*name`) or duplicate the mapping"
                ),
                path=path,
                line=i,
                col=col,
                snippet_lines=snippet_around(source_lines, i),
            )
        )
    return findings


def check_file(path: str | Path) -> list[Finding]:
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    source_lines = text.splitlines()
    findings = find_merge_key_findings(str(p), source_lines)
    try:
        doc, root_node = load_yaml_doc(text)
    except Exception as exc:  # noqa: BLE001
        findings.append(
            Finding(
                rule="GHA_RULE_22",
                message=f"YAML parse error: {exc}",
                path=str(p),
                line=1,
                col=1,
                snippet_lines=snippet_around(source_lines, 1),
            )
        )
        return findings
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
    path = _path_from_hook_payload(data)
    if not path or not is_gha_path(path) or not Path(path).is_file():
        print("{}")
        return 0
    findings = check_file(path)
    if not findings:
        print("{}")
        return 0
    print(json.dumps({"additional_context": format_report(findings)}))
    return 0


def run_cli(paths: list[str]) -> int:
    all_findings: list[Finding] = []
    for path in paths:
        if not Path(path).is_file():
            print(f"error: not a file: {path}", file=sys.stderr)
            return 2
        all_findings.extend(check_file(path))
    print(format_report(all_findings))
    return 1 if all_findings else 0


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args:
        return run_cli(args)
    raw = sys.stdin.read()
    if not raw.strip():
        print(
            "usage: check_gha.py <file.yml> [...]  OR pipe Cursor/Copilot hook JSON on stdin",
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
