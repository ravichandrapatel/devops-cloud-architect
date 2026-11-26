#!/usr/bin/env python3
"""Stdio MCP: read-only SonarQube quality-gate / scanner troubleshooting."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

import sonarclient as sonar

# mcp 2.x: MCPServer (FastMCP was 1.x). Pin is mcp==2.3.0 in requirements.txt.
READ_ONLY = ToolAnnotations(read_only_hint=True)

mcp = MCPServer(
    "sonarqube",
    version=sonar.SERVER_VERSION,
    instructions=(
        "Read-only SonarQube/SonarCloud analysis API. "
        "Quality gates, issues, hotspots, measures, scanner CE tasks. "
        "No system/admin/write tools. Host is SONAR_HOST_URL."
    ),
)


def _json(fn, **kwargs) -> str:
    try:
        data = fn(**kwargs)
    except sonar.SonarError as exc:
        raise ToolError(str(exc)) from exc
    return json.dumps(data, separators=(",", ":"))


@mcp.tool(annotations=READ_ONLY)
def quality_gate_status(
    project: str,
    branch: str | None = None,
    pull_request: str | None = None,
) -> str:
    """Quality gate status and assigned gate for a project (branch or PR)."""
    return _json(
        sonar.quality_gate_status,
        project=project,
        branch=branch,
        pull_request=pull_request,
    )


@mcp.tool(annotations=READ_ONLY)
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
) -> str:
    """Search issues. Defaults to new-code period and unresolved, for QG failures."""
    return _json(
        sonar.search_issues,
        project=project,
        branch=branch,
        pull_request=pull_request,
        severities=severities,
        types=types,
        statuses=statuses,
        rules=rules,
        since_leak_period=since_leak_period,
        resolved=resolved,
        page_size=page_size,
        page=page,
    )


@mcp.tool(annotations=READ_ONLY)
def search_hotspots(
    project: str,
    status: str | None = None,
    branch: str | None = None,
    pull_request: str | None = None,
    page_size: int | None = None,
    page: int | None = None,
) -> str:
    """Search security hotspots for a project (branch or PR)."""
    return _json(
        sonar.search_hotspots,
        project=project,
        status=status,
        branch=branch,
        pull_request=pull_request,
        page_size=page_size,
        page=page,
    )


@mcp.tool(annotations=READ_ONLY)
def component_measures(
    component: str,
    metric_keys: str,
    branch: str | None = None,
    pull_request: str | None = None,
) -> str:
    """Fetch measures (coverage, duplications, ratings) for a component."""
    return _json(
        sonar.component_measures,
        component=component,
        metric_keys=metric_keys,
        branch=branch,
        pull_request=pull_request,
    )


@mcp.tool(annotations=READ_ONLY)
def scanner_jobs(
    component: str | None = None,
    task_id: str | None = None,
    status: str | None = None,
    page_size: int | None = None,
) -> str:
    """Compute Engine / scanner tasks. task_id for one job, or component for current activity."""
    return _json(
        sonar.scanner_jobs,
        component=component,
        task_id=task_id,
        status=status,
        page_size=page_size,
    )


@mcp.tool(annotations=READ_ONLY)
def find_project(query: str | None = None, key: str | None = None) -> str:
    """Look up a project by key, or search projects by name/query."""
    return _json(sonar.find_project, query=query, key=key)


@mcp.tool(annotations=READ_ONLY)
def list_branches(project: str, include_pull_requests: bool = False) -> str:
    """List branches; optionally pull requests."""
    return _json(
        sonar.list_branches,
        project=project,
        include_pull_requests=include_pull_requests,
    )


@mcp.tool(annotations=READ_ONLY)
def show_rule(key: str) -> str:
    """Show a coding rule and where it is active (quality profiles)."""
    return _json(sonar.show_rule, key=key)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
