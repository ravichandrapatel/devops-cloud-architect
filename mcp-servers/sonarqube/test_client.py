#!/usr/bin/env python3
from __future__ import annotations

import asyncio
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sonarclient as client  # noqa: E402
import server  # noqa: E402

ENV = {
    "SONAR_HOST_URL": "https://sonar.example.com",
    "SONAR_TOKEN": "secret-token",
    "SONAR_ORGANIZATION": "acme",
}


class FakeOpener:
    def __init__(self, by_path: dict[str, dict] | None = None, status: int = 200):
        self.by_path = by_path or {}
        self.status = status
        self.calls: list[urllib.request.Request] = []

    def open(self, req, timeout=None):
        self.calls.append(req)
        path = urllib.parse.urlparse(req.full_url).path
        if self.status >= 400:
            raise urllib.error.HTTPError(
                req.full_url, self.status, "err", hdrs=None, fp=io.BytesIO(b"nope")
            )
        body = json.dumps(self.by_path.get(path, {"ok": True})).encode("utf-8")

        class _Resp:
            def read(self, n=-1):
                return body if n < 0 else body[:n]

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        return _Resp()


def kw(opener):
    return {"env": ENV, "opener": opener}


class ClientTests(unittest.TestCase):
    def test_blocks_system_and_writes(self):
        op = FakeOpener()
        with self.assertRaises(client.SonarError):
            client.sonar_get("/api/system/health", env=ENV, opener=op)
        with self.assertRaises(client.SonarError):
            client.sonar_get("/api/qualitygates/create", env=ENV, opener=op)
        with self.assertRaises(client.SonarError):
            client.sonar_get("/api/webhooks/list", env=ENV, opener=op)
        self.assertEqual(op.calls, [])

    def test_blocks_unknown_param(self):
        with self.assertRaises(client.SonarError):
            client.sonar_get(
                "/api/issues/search",
                {"componentKeys": "p", "evil": "1"},
                env=ENV,
                opener=FakeOpener(),
            )

    def test_rejects_bad_host(self):
        with self.assertRaises(client.SonarError):
            client.host_url({"SONAR_HOST_URL": "file:///etc/passwd"})
        with self.assertRaises(client.SonarError):
            client.host_url({"SONAR_HOST_URL": "https://user:pass@sonar.example.com"})
        with self.assertRaises(client.SonarError):
            client.host_url({})

    def test_get_only_bearer_not_in_query(self):
        op = FakeOpener({"/api/qualitygates/project_status": {"status": "OK"}})
        client.quality_gate_status("my.proj", **kw(op))
        self.assertGreaterEqual(len(op.calls), 1)
        req = op.calls[0]
        self.assertEqual(req.get_method(), "GET")
        self.assertEqual(req.get_header("Authorization"), "Bearer secret-token")
        self.assertEqual(req.get_header("User-agent"), client.USER_AGENT)
        self.assertNotIn("secret-token", req.full_url)
        self.assertIn("projectKey=my.proj", req.full_url)

    def test_org_injected_on_issues(self):
        op = FakeOpener({"/api/issues/search": {"issues": []}})
        client.search_issues("p", **kw(op))
        self.assertIn("organization=acme", op.calls[0].full_url)
        self.assertIn("sinceLeakPeriod=true", op.calls[0].full_url)
        self.assertIn("resolved=false", op.calls[0].full_url)

    def test_scanner_task_vs_activity(self):
        op = FakeOpener({"/api/ce/task": {"task": {"id": "A"}}})
        client.scanner_jobs(task_id="A1", **kw(op))
        self.assertTrue(op.calls[0].full_url.endswith("/api/ce/task?id=A1&additionalFields=stacktrace%2Cwarnings") or "id=A1" in op.calls[0].full_url)
        op2 = FakeOpener({"/api/ce/activity": {"tasks": []}})
        client.scanner_jobs(component="p", **kw(op2))
        self.assertIn("/api/ce/activity", op2.calls[0].full_url)
        self.assertIn("component=p", op2.calls[0].full_url)

    def test_http_error_surface(self):
        op = FakeOpener(status=401)
        with self.assertRaises(client.SonarError) as ctx:
            client.find_project(key="p", **kw(op))
        self.assertEqual(ctx.exception.status, 401)

    def test_measures_require_keys(self):
        with self.assertRaises(client.SonarError):
            client.component_measures("p", "  ", **kw(FakeOpener()))

    def test_truncated_body_returns_preview(self):
        blob = b'{"issues":"' + (b"x" * (client.MAX_BODY + 50)) + b'"}'

        class Big:
            def open(self, req, timeout=None):
                class _Resp:
                    def read(self, n=-1):
                        return blob if n < 0 else blob[:n]

                    def __enter__(self):
                        return self

                    def __exit__(self, *a):
                        return False

                return _Resp()

        data = client.sonar_get("/api/issues/search", {"componentKeys": "p"}, **kw(Big()))
        self.assertTrue(data["_truncated"])
        self.assertIn("preview", data)
        self.assertEqual(data["bytes_read"], client.MAX_BODY)

    def test_ps_rejects_garbage(self):
        with self.assertRaises(client.SonarError):
            client._ps("abc")
        with self.assertRaises(client.SonarError):
            client._ps(True)
        self.assertEqual(client._ps("40"), 40)
        self.assertEqual(client._ps(None), 20)

    def test_page_rejects_garbage(self):
        with self.assertRaises(client.SonarError):
            client._page("abc")
        with self.assertRaises(client.SonarError):
            client.search_issues("p", page="abc", **kw(FakeOpener()))
        self.assertIsNone(client._page(None))
        self.assertEqual(client._page("3"), 3)

    def test_nested_param_rejected(self):
        with self.assertRaises(client.SonarError):
            client.sonar_get(
                "/api/issues/search",
                {"componentKeys": {"a": 1}},
                **kw(FakeOpener()),
            )

    def test_scalar_list_joined(self):
        op = FakeOpener({"/api/issues/search": {"issues": []}})
        client.sonar_get(
            "/api/issues/search",
            {"componentKeys": "p", "severities": ["BLOCKER", "CRITICAL"]},
            **kw(op),
        )
        self.assertIn("severities=BLOCKER%2CCRITICAL", op.calls[0].full_url)

    def test_require_project_and_key(self):
        op = FakeOpener()
        with self.assertRaises(client.SonarError):
            client.quality_gate_status("  ", **kw(op))
        with self.assertRaises(client.SonarError):
            client.show_rule(" ", **kw(op))
        with self.assertRaises(client.SonarError):
            client.find_project(query="  ", **kw(op))
        self.assertEqual(op.calls, [])

    def test_blocks_cross_host_redirect(self):
        req = urllib.request.Request("https://sonar.example.com/api/issues/search")
        handler = client._SameHostRedirect()
        with self.assertRaises(client.SonarError):
            handler.redirect_request(
                req, None, 302, "Found", {}, "https://evil.example/steal"
            )

    def test_blocks_tls_downgrade_redirect(self):
        req = urllib.request.Request("https://sonar.example.com/api/issues/search")
        handler = client._SameHostRedirect()
        with self.assertRaises(client.SonarError) as ctx:
            handler.redirect_request(
                req,
                None,
                302,
                "Found",
                {},
                "http://sonar.example.com/api/issues/search",
            )
        self.assertIn("TLS", str(ctx.exception))

    def test_scanner_jobs_requires_component_or_task(self):
        op = FakeOpener()
        with self.assertRaises(client.SonarError):
            client.scanner_jobs(**kw(op))
        self.assertEqual(op.calls, [])
        op2 = FakeOpener({"/api/ce/activity": {"tasks": []}})
        client.scanner_jobs(component="p", **kw(op2))
        self.assertIn("component=p", op2.calls[0].full_url)


class ServerTests(unittest.TestCase):
    EXPECTED = {
        "quality_gate_status",
        "search_issues",
        "search_hotspots",
        "component_measures",
        "scanner_jobs",
        "find_project",
        "list_branches",
        "show_rule",
    }

    def test_in_memory_list_and_errors(self):
        from mcp import Client

        async def _run():
            async with Client(server.mcp) as c:
                self.assertEqual(c.server_info.name, "sonarqube")
                listed = await c.list_tools()
                names = {t.name for t in listed.tools}
                self.assertEqual(names, self.EXPECTED)
                for tool in listed.tools:
                    hint = getattr(tool.annotations, "read_only_hint", None)
                    self.assertIs(hint, True, tool.name)
                blob = json.dumps(
                    [{"name": t.name, "description": t.description} for t in listed.tools]
                )
                for banned in ("create", "update", "delete", "webhook", "system"):
                    self.assertNotIn(banned, blob)
                missing = await c.call_tool("delete_project", {})
                self.assertTrue(missing.is_error)
                bad = await c.call_tool("find_project", {})
                self.assertTrue(bad.is_error)
                self.assertIn("query or key", bad.content[0].text)

        asyncio.run(_run())

    def test_stdio_initialize_from_other_cwd(self):
        here = pathlib.Path(__file__).resolve().parent
        script = here / "server.py"
        venv_py = here / ".venv" / "bin" / "python"
        exe = str(venv_py) if venv_py.exists() else sys.executable
        payload = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "test", "version": "0"},
                },
            },
            separators=(",", ":"),
        ) + "\n"
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [exe, "-B", str(script)],
                input=payload.encode(),
                capture_output=True,
                timeout=5,
                cwd=tmp,
                env=env,
            )
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        self.assertFalse(proc.stdout.startswith(b"Content-Length"))
        reply = json.loads(proc.stdout.splitlines()[0])
        self.assertEqual(reply["result"]["serverInfo"]["name"], "sonarqube")

    def test_sdk_is_v2_mcpserver(self):
        from mcp.server import MCPServer

        self.assertIsInstance(server.mcp, MCPServer)
        with self.assertRaises(ModuleNotFoundError):
            import mcp.server.fastmcp  # noqa: F401


if __name__ == "__main__":
    unittest.main()
