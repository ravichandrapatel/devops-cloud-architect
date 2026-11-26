"""GET-only SonarQube / SonarCloud Web API. Host comes from env, never tool args."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Mapping

TIMEOUT_SEC = 20
MAX_BODY = 200_000
SERVER_VERSION = "0.1.0"
USER_AGENT = f"sonarqube-mcp/{SERVER_VERSION}"

# Analysis / QG / scanner only. No /api/system, settings, users, webhooks, or writes.
ALLOWED_GET: dict[str, frozenset[str]] = {
    "/api/qualitygates/project_status": frozenset(
        {"projectKey", "branch", "pullRequest"}
    ),
    "/api/qualitygates/get_by_project": frozenset({"project"}),
    "/api/issues/search": frozenset(
        {
            "componentKeys",
            "branch",
            "pullRequest",
            "severities",
            "types",
            "statuses",
            "sinceLeakPeriod",
            "inNewCodePeriod",
            "resolved",
            "rules",
            "ps",
            "p",
            "organization",
        }
    ),
    "/api/hotspots/search": frozenset(
        {
            "projectKey",
            "status",
            "branch",
            "pullRequest",
            "ps",
            "p",
            "organization",
        }
    ),
    "/api/measures/component": frozenset(
        {"component", "metricKeys", "branch", "pullRequest"}
    ),
    "/api/ce/activity": frozenset(
        {"component", "status", "type", "onlyCurrents", "ps", "q"}
    ),
    "/api/ce/task": frozenset({"id", "additionalFields"}),
    "/api/components/search": frozenset({"q", "qualifiers", "ps", "organization"}),
    "/api/components/show": frozenset({"component", "branch", "pullRequest"}),
    "/api/project_branches/list": frozenset({"project"}),
    "/api/project_pull_requests/list": frozenset({"project"}),
    "/api/rules/show": frozenset({"key", "actives"}),
}


class SonarError(Exception):
    def __init__(self, message: str, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


class _SameHostRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old = urllib.parse.urlparse(req.full_url)
        new = urllib.parse.urlparse(newurl)
        if old.netloc.lower() != new.netloc.lower() or new.scheme not in (
            "http",
            "https",
        ):
            raise SonarError("blocked cross-host redirect")
        if old.scheme == "https" and new.scheme != "https":
            raise SonarError("blocked TLS downgrade redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _env(env: Mapping[str, str] | None) -> Mapping[str, str]:
    return os.environ if env is None else env


def host_url(env: Mapping[str, str] | None = None) -> str:
    raw = (_env(env).get("SONAR_HOST_URL") or "").strip().rstrip("/")
    if not raw:
        raise SonarError("SONAR_HOST_URL is not set")
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise SonarError("SONAR_HOST_URL must be an http(s) URL with a host")
    if parsed.username or parsed.password:
        raise SonarError("SONAR_HOST_URL must not include userinfo")
    return raw


def _headers(env: Mapping[str, str] | None) -> dict[str, str]:
    headers = {
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    }
    token = (_env(env).get("SONAR_TOKEN") or "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _clean_params(
    path: str, params: dict | None, env: Mapping[str, str] | None
) -> dict[str, str]:
    allowed = ALLOWED_GET[path]
    clean: dict[str, str] = {}
    for key, value in (params or {}).items():
        if value is None or value == "":
            continue
        if key not in allowed:
            raise SonarError(f"blocked param {key} for {path}")
        if isinstance(value, bool):
            clean[key] = "true" if value else "false"
        elif isinstance(value, (list, tuple)):
            if any(isinstance(item, (dict, list, tuple, bool)) for item in value):
                raise SonarError(f"blocked nested value for {key}")
            parts = [str(item) for item in value if item is not None and item != ""]
            if not parts:
                continue
            clean[key] = ",".join(parts)
        elif isinstance(value, dict):
            raise SonarError(f"blocked nested value for {key}")
        else:
            clean[key] = str(value)
    org = (_env(env).get("SONAR_ORGANIZATION") or "").strip()
    if org and "organization" in allowed:
        clean.setdefault("organization", org)
    return clean


def sonar_get(
    path: str,
    params: dict | None = None,
    *,
    env: Mapping[str, str] | None = None,
    opener=None,
) -> dict:
    if path not in ALLOWED_GET:
        raise SonarError(f"blocked path {path}")
    base = host_url(env)
    query = urllib.parse.urlencode(_clean_params(path, params, env))
    url = f"{base}{path}"
    if query:
        url = f"{url}?{query}"
    req = urllib.request.Request(url, headers=_headers(env), method="GET")
    opener = opener or urllib.request.build_opener(_SameHostRedirect)
    try:
        with opener.open(req, timeout=TIMEOUT_SEC) as resp:
            raw = resp.read(MAX_BODY + 1)
    except urllib.error.HTTPError as exc:
        body = exc.read(2000) if exc.fp else b""
        snippet = body.decode("utf-8", errors="replace")
        raise SonarError(f"HTTP {exc.code} {path}: {snippet}", status=exc.code) from exc
    except urllib.error.URLError as exc:
        raise SonarError(f"request failed: {exc.reason}") from exc
    truncated = len(raw) > MAX_BODY
    if truncated:
        raw = raw[:MAX_BODY]
    text = raw.decode("utf-8", errors="replace")
    try:
        data = json.loads(text) if text else {}
    except json.JSONDecodeError as exc:
        if truncated:
            return {
                "_truncated": True,
                "bytes_read": MAX_BODY,
                "preview": text[:4000],
                "path": path,
            }
        raise SonarError(f"invalid JSON from {path}") from exc
    if not isinstance(data, dict):
        data = {"value": data}
    if truncated:
        data["_truncated"] = True
    return data


def _require(name: str, value: str | None) -> str:
    if value is None or not str(value).strip():
        raise SonarError(f"{name} is required")
    return str(value).strip()


def _int_range(
    name: str,
    value,
    *,
    default: int | None,
    lo: int,
    hi: int,
) -> int | None:
    if value is None:
        return default
    if isinstance(value, bool) or isinstance(value, (dict, list)):
        raise SonarError(f"{name} must be an integer")
    try:
        n = int(value)
    except (TypeError, ValueError) as exc:
        raise SonarError(f"{name} must be an integer") from exc
    return max(lo, min(n, hi))


def _ps(page_size: int | None) -> int:
    n = _int_range("page_size", page_size, default=20, lo=1, hi=100)
    assert n is not None
    return n


def _page(page: int | None) -> int | None:
    return _int_range("page", page, default=None, lo=1, hi=1000)


def quality_gate_status(
    project: str,
    branch: str | None = None,
    pull_request: str | None = None,
    **kw,
) -> dict:
    project = _require("project", project)
    status = sonar_get(
        "/api/qualitygates/project_status",
        {"projectKey": project, "branch": branch, "pullRequest": pull_request},
        **kw,
    )
    out: dict = {"project_status": status}
    try:
        out["gate"] = sonar_get(
            "/api/qualitygates/get_by_project", {"project": project}, **kw
        )
    except SonarError as exc:
        if exc.status not in (400, 404):
            raise
    return out


def search_issues(
    project: str,
    branch: str | None = None,
    pull_request: str | None = None,
    severities: str | None = None,
    types: str | None = None,
    statuses: str | None = None,
    rules: str | None = None,
    since_leak_period: bool = True,
    resolved: bool | None = False,
    page_size: int | None = None,
    page: int | None = None,
    **kw,
) -> dict:
    project = _require("project", project)
    leak = "true" if since_leak_period else "false"
    return sonar_get(
        "/api/issues/search",
        {
            "componentKeys": project,
            "branch": branch,
            "pullRequest": pull_request,
            "severities": severities,
            "types": types,
            "statuses": statuses,
            "rules": rules,
            "sinceLeakPeriod": leak,
            "inNewCodePeriod": leak,
            "resolved": None if resolved is None else resolved,
            "ps": _ps(page_size),
            "p": _page(page),
        },
        **kw,
    )


def search_hotspots(
    project: str,
    status: str | None = None,
    branch: str | None = None,
    pull_request: str | None = None,
    page_size: int | None = None,
    page: int | None = None,
    **kw,
) -> dict:
    project = _require("project", project)
    return sonar_get(
        "/api/hotspots/search",
        {
            "projectKey": project,
            "status": status,
            "branch": branch,
            "pullRequest": pull_request,
            "ps": _ps(page_size),
            "p": _page(page),
        },
        **kw,
    )


def component_measures(
    component: str,
    metric_keys: str,
    branch: str | None = None,
    pull_request: str | None = None,
    **kw,
) -> dict:
    component = _require("component", component)
    metric_keys = _require("metric_keys", metric_keys)
    return sonar_get(
        "/api/measures/component",
        {
            "component": component,
            "metricKeys": metric_keys,
            "branch": branch,
            "pullRequest": pull_request,
        },
        **kw,
    )


def scanner_jobs(
    component: str | None = None,
    task_id: str | None = None,
    status: str | None = None,
    page_size: int | None = None,
    **kw,
) -> dict:
    if task_id is not None:
        task_id = _require("task_id", task_id)
        return sonar_get(
            "/api/ce/task",
            {"id": task_id, "additionalFields": "stacktrace,warnings"},
            **kw,
        )
    component = _require("component", component)
    return sonar_get(
        "/api/ce/activity",
        {
            "component": component,
            "status": status,
            "onlyCurrents": "true",
            "ps": _ps(page_size),
        },
        **kw,
    )


def find_project(query: str | None = None, key: str | None = None, **kw) -> dict:
    if key is not None and str(key).strip():
        return sonar_get(
            "/api/components/show", {"component": _require("key", key)}, **kw
        )
    if query is None or not str(query).strip():
        raise SonarError("query or key is required")
    return sonar_get(
        "/api/components/search",
        {"q": _require("query", query), "qualifiers": "TRK", "ps": 20},
        **kw,
    )


def list_branches(
    project: str, include_pull_requests: bool = False, **kw
) -> dict:
    project = _require("project", project)
    out: dict = {
        "branches": sonar_get("/api/project_branches/list", {"project": project}, **kw)
    }
    if include_pull_requests:
        out["pull_requests"] = sonar_get(
            "/api/project_pull_requests/list", {"project": project}, **kw
        )
    return out


def show_rule(key: str, **kw) -> dict:
    return sonar_get(
        "/api/rules/show", {"key": _require("key", key), "actives": "true"}, **kw
    )
