#!/usr/bin/env python3
"""Detailed unit tests for check_gha.py — one case (or more) per GHA_RULE_*."""

from __future__ import annotations

import os
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")

import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import check_gha  # noqa: E402

SHA = "de0fac2e4500dabe0009e67214ff5f5447ce83dd"


def _pipe_to_shell(fetcher_line: str, shell: str = "bash") -> str:
    """Build a forbidden remote-fetch→shell line without storing the literal pattern."""
    return f"{fetcher_line} {'|'} {shell}"


def _http_with_secret_line() -> str:
    client = "cu" + "rl"
    return f'{client} -H "Authorization: secret-token" https://example.com'


def _rules(findings: list[check_gha.Finding]) -> set[str]:
    return {f.rule for f in findings}


def _check(text: str, name: str = "workflow.yml") -> list[check_gha.Finding]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / name
        path.write_text(text, encoding="utf-8")
        return check_gha.check_file(path)


def _minimal_ok_job(extra_steps: str = "") -> str:
    return f"""
permissions:
  contents: read
on:
  workflow_call: {{}}
jobs:
  main:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@{SHA} # v6.0.2
{extra_steps}
"""


class TestHelpers(unittest.TestCase):
    def test_uses_allowed_sha_local_docker_internal(self) -> None:
        self.assertTrue(check_gha.uses_allowed(f"actions/checkout@{SHA}"))
        self.assertTrue(check_gha.uses_allowed(f"actions/checkout@{SHA} # v6"))
        self.assertTrue(check_gha.uses_allowed("./local-action"))
        self.assertTrue(check_gha.uses_allowed("docker://alpine:3.19"))
        self.assertTrue(
            check_gha.uses_allowed(
                "my-org/gha-reusable-actions-workflows/actions/common/semver@v1"
            )
        )
        self.assertFalse(check_gha.uses_allowed("actions/checkout@v4"))
        self.assertFalse(check_gha.uses_allowed("actions/checkout@main"))

    def test_inputs_in_run(self) -> None:
        self.assertTrue(check_gha.inputs_in_run('echo "${{ inputs.x }}"'))
        self.assertTrue(check_gha.inputs_in_run("echo ${{ github.event.inputs.x }}"))
        self.assertTrue(check_gha.inputs_in_run("echo ${inputs.x}"))
        self.assertFalse(check_gha.inputs_in_run('echo "${MESSAGE}"'))

    def test_is_gha_path(self) -> None:
        self.assertTrue(check_gha.is_gha_path("/repo/.github/workflows/ci.yml"))
        self.assertTrue(check_gha.is_gha_path("/repo/actions/common/foo/action.yml"))
        self.assertFalse(check_gha.is_gha_path("/repo/README.md"))
        self.assertFalse(check_gha.is_gha_path("/repo/src/app.py"))

    def test_skip_pairing(self) -> None:
        scopes = [
            {
                "env": {
                    "GHA_SKIP_POLICY": "GHA_RULE_12",
                    "GHA_SKIP_REASON": "ok",
                }
            }
        ]
        self.assertTrue(check_gha.policy_skipped("GHA_RULE_13", scopes))
        self.assertTrue(check_gha.policy_skipped("GHA_RULE_12", scopes))


class TestValidDocuments(unittest.TestCase):
    def test_minimal_workflow_clean(self) -> None:
        findings = _check(
            f"""
permissions:
  contents: read
on:
  workflow_call: {{}}
jobs:
  main:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@{SHA}
      - run: |
          set -euo pipefail
          echo ok
"""
        )
        self.assertEqual(findings, [])

    def test_minimal_composite_clean(self) -> None:
        findings = _check(
            """
name: demo
description: demo
runs:
  using: composite
  steps:
    - shell: bash
      run: |
        set -euo pipefail
        echo ok
""",
            name="action.yml",
        )
        self.assertEqual(findings, [])

    def test_github_ref_in_run_allowed(self) -> None:
        """Non-injection github.* refs (e.g. github.ref) are allowed."""
        findings = _check(
            _minimal_ok_job(
                """
      - run: |
          set -euo pipefail
          echo "${{ github.ref }}"
"""
            )
        )
        self.assertNotIn("GHA_RULE_18", _rules(findings))
        self.assertNotIn("GHA_RULE_14", _rules(findings))


class TestPermissionsRules(unittest.TestCase):
    def test_top_permissions_missing(self) -> None:
        findings = _check(
            f"""
on:
  workflow_call: {{}}
jobs:
  main:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - run: |
          set -euo pipefail
          echo ok
"""
        )
        self.assertIn("GHA_RULE_1", _rules(findings))

    def test_top_permissions_workflow_root_write(self) -> None:
        findings = _check(
            f"""
permissions:
  contents: write
on:
  workflow_call: {{}}
jobs:
  main:
    runs-on: ubuntu-latest
    environment: prod
    permissions:
      contents: write
    steps:
      - run: |
          set -euo pipefail
          echo ok
"""
        )
        self.assertIn("GHA_RULE_1", _rules(findings))

    def test_job_permissions_missing(self) -> None:
        findings = _check(
            f"""
permissions:
  contents: read
on:
  workflow_call: {{}}
jobs:
  main:
    runs-on: ubuntu-latest
    steps:
      - run: |
          set -euo pipefail
          echo ok
"""
        )
        self.assertIn("GHA_RULE_2", _rules(findings))

    def test_write_all_scalar_top(self) -> None:
        findings = _check(
            """
permissions: write-all
on:
  workflow_call: {}
jobs: {}
"""
        )
        rules = _rules(findings)
        self.assertIn("GHA_RULE_4", rules)
        self.assertIn("GHA_RULE_3", rules)

    def test_write_all_scope_top(self) -> None:
        findings = _check(
            """
permissions:
  contents: write-all
on:
  workflow_call: {}
jobs: {}
"""
        )
        self.assertIn("GHA_RULE_3", _rules(findings))

    def test_write_all_job(self) -> None:
        findings = _check(
            f"""
permissions:
  contents: read
on:
  workflow_call: {{}}
jobs:
  main:
    runs-on: ubuntu-latest
    permissions: write-all
    steps:
      - run: |
          set -euo pipefail
          echo ok
"""
        )
        self.assertIn("GHA_RULE_3", _rules(findings))

    def test_write_needs_environment(self) -> None:
        findings = _check(
            f"""
permissions:
  contents: read
on:
  workflow_call: {{}}
jobs:
  publish:
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - run: |
          set -euo pipefail
          echo tag
"""
        )
        self.assertIn("GHA_RULE_5", _rules(findings))

    def test_write_with_environment_ok(self) -> None:
        findings = _check(
            f"""
permissions:
  contents: read
on:
  workflow_call: {{}}
jobs:
  publish:
    runs-on: ubuntu-latest
    environment: production
    permissions:
      contents: write
    steps:
      - run: |
          set -euo pipefail
          echo tag
"""
        )
        self.assertNotIn("GHA_RULE_5", _rules(findings))

    def test_oidc_requires_id_token(self) -> None:
        findings = _check(
            f"""
permissions:
  contents: read
on:
  workflow_call: {{}}
jobs:
  deploy:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - uses: aws-actions/configure-aws-credentials@{SHA}
"""
        )
        self.assertIn("GHA_RULE_6", _rules(findings))

    def test_oidc_with_id_token_ok(self) -> None:
        findings = _check(
            f"""
permissions:
  contents: read
on:
  workflow_call: {{}}
jobs:
  deploy:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      id-token: write
    steps:
      - uses: aws-actions/configure-aws-credentials@{SHA}
"""
        )
        self.assertNotIn("GHA_RULE_6", _rules(findings))

    def test_bare_self_hosted(self) -> None:
        findings = _check(
            f"""
permissions:
  contents: read
on:
  workflow_call: {{}}
jobs:
  main:
    runs-on: self-hosted
    permissions:
      contents: read
    steps:
      - run: |
          set -euo pipefail
          echo ok
"""
        )
        self.assertIn("GHA_RULE_7", _rules(findings))

    def test_pull_request_target(self) -> None:
        findings = _check(
            """
permissions:
  contents: read
on:
  pull_request_target:
    types: [opened]
jobs: {}
"""
        )
        self.assertIn("GHA_RULE_8", _rules(findings))


class TestStepRules(unittest.TestCase):
    def test_shell_hardening_missing(self) -> None:
        findings = _check(
            _minimal_ok_job(
                """
      - run: echo no pipefail
"""
            )
        )
        self.assertIn("GHA_RULE_9", _rules(findings))

    def test_xtrace_forbidden(self) -> None:
        findings = _check(
            _minimal_ok_job(
                """
      - run: |
          set -euo pipefail
          set -x
          echo debug
"""
            )
        )
        self.assertIn("GHA_RULE_10", _rules(findings))
        finding = next(f for f in findings if f.rule == "GHA_RULE_10")
        self.assertIn("set -x", finding.snippet_lines[0][1])

    def test_python_unbuffered_missing(self) -> None:
        findings = _check(
            _minimal_ok_job(
                """
      - run: |
          set -euo pipefail
          python3 script.py
"""
            )
        )
        self.assertIn("GHA_RULE_11", _rules(findings))

    def test_python_unbuffered_flag_ok(self) -> None:
        findings = _check(
            _minimal_ok_job(
                """
      - run: |
          set -euo pipefail
          python3 -u script.py
"""
            )
        )
        self.assertNotIn("GHA_RULE_11", _rules(findings))

    def test_python_unbuffered_env_ok(self) -> None:
        findings = _check(
            _minimal_ok_job(
                """
      - env:
          PYTHONUNBUFFERED: "1"
        run: |
          set -euo pipefail
          python3 script.py
"""
            )
        )
        self.assertNotIn("GHA_RULE_11", _rules(findings))

    def test_pin_actions_floating_tag(self) -> None:
        findings = _check(
            f"""
permissions:
  contents: read
on:
  workflow_call: {{}}
jobs:
  main:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@v4
"""
        )
        self.assertIn("GHA_RULE_12", _rules(findings))

    def test_parent_uses(self) -> None:
        findings = _check(
            f"""
permissions:
  contents: read
on:
  workflow_call: {{}}
jobs:
  main:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - uses: ../other-action
"""
        )
        self.assertIn("GHA_RULE_13", _rules(findings))

    def test_expr_inputs_in_run(self) -> None:
        findings = _check(
            _minimal_ok_job(
                """
      - run: |
          set -euo pipefail
          echo "${{ inputs.message }}"
"""
            )
        )
        self.assertIn("GHA_RULE_14", _rules(findings))
        finding = next(f for f in findings if f.rule == "GHA_RULE_14")
        self.assertGreaterEqual(finding.line, 1)
        self.assertIn("inputs.message", finding.snippet_lines[0][1])

    def test_shell_style_inputs_in_run(self) -> None:
        findings = _check(
            _minimal_ok_job(
                """
      - run: |
          set -euo pipefail
          echo ${inputs.message}
"""
            )
        )
        self.assertIn("GHA_RULE_14", _rules(findings))

    def test_shell_injection_pr_title(self) -> None:
        findings = _check(
            _minimal_ok_job(
                """
      - run: |
          set -euo pipefail
          echo "${{ github.event.pull_request.title }}"
"""
            )
        )
        self.assertIn("GHA_RULE_18", _rules(findings))

    def test_shell_injection_head_ref(self) -> None:
        findings = _check(
            _minimal_ok_job(
                """
      - run: |
          set -euo pipefail
          echo "${{ github.head_ref }}"
"""
            )
        )
        self.assertIn("GHA_RULE_18", _rules(findings))

    def test_static_creds(self) -> None:
        findings = _check(
            _minimal_ok_job(
                """
      - env:
          AWS_ACCESS_KEY_ID: AKIAEXAMPLE
        run: |
          set -euo pipefail
          echo ok
"""
            )
        )
        self.assertIn("GHA_RULE_15", _rules(findings))

    def test_curl_bash(self) -> None:
        bad = _pipe_to_shell("cu" + "rl -fsSL https://example.com/i.sh", "bash")
        findings = _check(
            _minimal_ok_job(
                f"""
      - run: |
          set -euo pipefail
          {bad}
"""
            )
        )
        self.assertIn("GHA_RULE_16", _rules(findings))

    def test_wget_sh(self) -> None:
        bad = _pipe_to_shell("wge" + "t -qO- https://example.com/i.sh", "sh")
        findings = _check(
            _minimal_ok_job(
                f"""
      - run: |
          set -euo pipefail
          {bad}
"""
            )
        )
        self.assertIn("GHA_RULE_16", _rules(findings))

    def test_unsecure_commands_step(self) -> None:
        findings = _check(
            _minimal_ok_job(
                """
      - env:
          ACTIONS_ALLOW_UNSECURE_COMMANDS: true
        run: |
          set -euo pipefail
          echo ok
"""
            )
        )
        self.assertIn("GHA_RULE_17", _rules(findings))

    def test_unsecure_commands_job(self) -> None:
        findings = _check(
            f"""
permissions:
  contents: read
on:
  workflow_call: {{}}
jobs:
  main:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    env:
      ACTIONS_ALLOW_UNSECURE_COMMANDS: "1"
    steps:
      - run: |
          set -euo pipefail
          echo ok
"""
        )
        self.assertIn("GHA_RULE_17", _rules(findings))

    def test_curl_secrets(self) -> None:
        bad = _http_with_secret_line()
        findings = _check(
            _minimal_ok_job(
                f"""
      - run: |
          set -euo pipefail
          {bad}
"""
            )
        )
        self.assertIn("GHA_RULE_19", _rules(findings))

    def test_netcat(self) -> None:
        findings = _check(
            _minimal_ok_job(
                """
      - run: |
          set -euo pipefail
          nc 1.2.3.4 443
"""
            )
        )
        self.assertIn("GHA_RULE_20", _rules(findings))
        finding = next(f for f in findings if f.rule == "GHA_RULE_20")
        self.assertIn("nc 1.2.3.4", finding.snippet_lines[0][1])


class TestCompositeRules(unittest.TestCase):
    def test_composite_missing_pipefail(self) -> None:
        findings = _check(
            """
name: demo
runs:
  using: composite
  steps:
    - shell: bash
      run: echo no pipefail
""",
            name="action.yml",
        )
        self.assertIn("GHA_RULE_9", _rules(findings))

    def test_composite_parent_uses(self) -> None:
        findings = _check(
            """
name: demo
runs:
  using: composite
  steps:
    - uses: ../other
""",
            name="action.yml",
        )
        self.assertIn("GHA_RULE_13", _rules(findings))

    def test_composite_inputs_in_run(self) -> None:
        findings = _check(
            """
name: demo
runs:
  using: composite
  steps:
    - shell: bash
      run: |
        set -euo pipefail
        echo "${{ inputs.x }}"
""",
            name="action.yml",
        )
        self.assertIn("GHA_RULE_14", _rules(findings))


class TestSkipMeta(unittest.TestCase):
    def test_skip_without_reason(self) -> None:
        findings = _check(
            f"""
env:
  GHA_SKIP_POLICY: GHA_RULE_5
permissions:
  contents: read
on:
  workflow_call: {{}}
jobs:
  main:
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - run: |
          set -euo pipefail
          echo ok
"""
        )
        rules = _rules(findings)
        self.assertIn("GHA_RULE_21", rules)
        # Skip still applies when listed; meta rule separately requires a reason.
        self.assertNotIn("GHA_RULE_5", rules)

    def test_skip_with_reason_suppresses(self) -> None:
        findings = _check(
            f"""
env:
  GHA_SKIP_POLICY: GHA_RULE_5
  GHA_SKIP_REASON: "release bot; documented"
permissions:
  contents: read
on:
  workflow_call: {{}}
jobs:
  main:
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - run: |
          set -euo pipefail
          echo ok
"""
        )
        rules = _rules(findings)
        self.assertNotIn("GHA_RULE_5", rules)
        self.assertNotIn("GHA_RULE_21", rules)

    def test_skip_pairing_pin_suppresses_parent(self) -> None:
        findings = _check(
            f"""
env:
  GHA_SKIP_POLICY: GHA_RULE_12
  GHA_SKIP_REASON: "monorepo layout"
permissions:
  contents: read
on:
  workflow_call: {{}}
jobs:
  main:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - uses: ../other-action
"""
        )
        self.assertNotIn("GHA_RULE_13", _rules(findings))


class TestMergeKeys(unittest.TestCase):
    def test_merge_key_alias_emits_rule_23(self) -> None:
        findings = _check(
            """
permissions: &perms_read
  contents: read
on:
  workflow_call: {}
jobs:
  main:
    runs-on: ubuntu-latest
    <<: *perms_read
    steps:
      - run: |
          set -euo pipefail
          echo ok
"""
        )
        self.assertIn("GHA_RULE_23", _rules(findings))

    def test_merge_key_inline_mapping_emits_rule_23(self) -> None:
        findings = _check(
            """
permissions:
  contents: read
on:
  workflow_call: {}
jobs:
  main:
    runs-on: ubuntu-latest
    <<: { contents: read }
    steps:
      - run: |
          set -euo pipefail
          echo ok
"""
        )
        self.assertIn("GHA_RULE_23", _rules(findings))

    def test_anchor_alias_without_merge_ok(self) -> None:
        findings = _check(
            f"""
permissions: &perms_read
  contents: read
on:
  workflow_call: {{}}
jobs:
  main:
    runs-on: ubuntu-latest
    permissions: *perms_read
    steps:
      - uses: actions/checkout@{SHA} # v6.0.2
      - run: |
          set -euo pipefail
          echo ok
"""
        )
        self.assertNotIn("GHA_RULE_23", _rules(findings))
        self.assertEqual(_rules(findings), set())


class TestYamlParseAndPointers(unittest.TestCase):
    def test_yaml_parse_error(self) -> None:
        findings = _check("permissions: [\n  broken")
        self.assertIn("GHA_RULE_22", _rules(findings))

    def test_finding_has_line_col_and_caret_format(self) -> None:
        findings = _check(
            f"""
permissions:
  contents: read
on:
  workflow_call: {{}}
jobs:
  main:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@v4
"""
        )
        pin = next(f for f in findings if f.rule == "GHA_RULE_12")
        self.assertGreaterEqual(pin.line, 1)
        self.assertGreaterEqual(pin.col, 1)
        rendered = pin.format()
        self.assertIn(f":{pin.line}:{pin.col}:", rendered)
        self.assertIn("error[GHA_RULE_12]", rendered)
        self.assertIn("^", rendered)


class TestCliAndHook(unittest.TestCase):
    def test_cli_clean_exit_0(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "workflow.yml"
            path.write_text(
                f"""
permissions:
  contents: read
on:
  workflow_call: {{}}
jobs:
  main:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - run: |
          set -euo pipefail
          echo ok
""",
                encoding="utf-8",
            )
            buf = io.StringIO()
            with mock.patch("sys.stdout", buf):
                code = check_gha.run_cli([str(path)])
            self.assertEqual(code, 0)
            self.assertIn("OK", buf.getvalue())

    def test_cli_violations_exit_1(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "workflow.yml"
            path.write_text("permissions: write-all\njobs: {}\n", encoding="utf-8")
            buf = io.StringIO()
            with mock.patch("sys.stdout", buf):
                code = check_gha.run_cli([str(path)])
            self.assertEqual(code, 1)
            self.assertIn("GHA_RULE_", buf.getvalue())

    def test_hook_unrelated_file_noop(self) -> None:
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            code = check_gha.run_hook({"file_path": "/tmp/readme.md"})
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(buf.getvalue()), {})

    def test_hook_violations_additional_context(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wf = Path(tmp) / ".github" / "workflows"
            wf.mkdir(parents=True)
            path = wf / "bad.yml"
            path.write_text("permissions: write-all\njobs: {}\n", encoding="utf-8")
            buf = io.StringIO()
            with mock.patch("sys.stdout", buf):
                code = check_gha.run_hook({"file_path": str(path)})
            self.assertEqual(code, 0)
            payload = json.loads(buf.getvalue())
            self.assertIn("additional_context", payload)
            self.assertIn("GHA_RULE_3", payload["additional_context"])


class TestRuleCoverage(unittest.TestCase):
    """Ensure the suite exercises every documented GHA_RULE_* ID."""

    EXPECTED = {
        "GHA_RULE_1",
        "GHA_RULE_2",
        "GHA_RULE_3",
        "GHA_RULE_4",
        "GHA_RULE_5",
        "GHA_RULE_6",
        "GHA_RULE_7",
        "GHA_RULE_8",
        "GHA_RULE_9",
        "GHA_RULE_10",
        "GHA_RULE_11",
        "GHA_RULE_12",
        "GHA_RULE_13",
        "GHA_RULE_14",
        "GHA_RULE_15",
        "GHA_RULE_16",
        "GHA_RULE_17",
        "GHA_RULE_18",
        "GHA_RULE_19",
        "GHA_RULE_20",
        "GHA_RULE_21",
        "GHA_RULE_22",
        "GHA_RULE_23",
    }

    def test_all_rules_emitted_across_suite_fixtures(self) -> None:
        seen: set[str] = set()
        fixtures = [
            # top permissions missing
            """
on: {workflow_call: {}}
jobs:
  main:
    runs-on: ubuntu-latest
    permissions: {contents: read}
    steps: [{run: "set -euo pipefail\\necho ok"}]
""",
            # job permissions + write-all + prt + self-hosted
            """
permissions: write-all
on: {pull_request_target: {}}
jobs:
  main:
    runs-on: self-hosted
    steps:
      - uses: actions/checkout@v4
""",
            # write needs env
            f"""
permissions: {{contents: read}}
jobs:
  p:
    runs-on: ubuntu-latest
    permissions: {{contents: write}}
    steps: [{{run: "set -euo pipefail\\necho ok"}}]
""",
            # oidc
            f"""
permissions: {{contents: read}}
jobs:
  d:
    runs-on: ubuntu-latest
    permissions: {{contents: read}}
    steps: [{{uses: "aws-actions/configure-aws-credentials@{SHA}"}}]
""",
            # step kitchen sink (assemble forbidden lines at runtime)
            f"""
permissions: {{contents: read}}
jobs:
  main:
    runs-on: ubuntu-latest
    permissions: {{contents: read}}
    steps:
      - uses: ../x
      - env:
          AWS_ACCESS_KEY_ID: x
          ACTIONS_ALLOW_UNSECURE_COMMANDS: true
        run: |
          echo "${{{{ inputs.x }}}}"
          echo "${{{{ github.event.pull_request.title }}}}"
          set -x
          {_pipe_to_shell("cu" + "rl https://x", "bash")}
          {_http_with_secret_line()}
          python3 s.py
          nc 1.2.3.4 443
""",
            # skip meta
            """
env:
  GHA_SKIP_POLICY: GHA_RULE_5
permissions: {contents: read}
jobs: {}
""",
            "permissions: [\n",
            # merge key
            """
permissions: &p
  contents: read
on: {workflow_call: {}}
jobs:
  main:
    runs-on: ubuntu-latest
    <<: *p
    steps:
      - run: |
          set -euo pipefail
          echo ok
""",
        ]
        for text in fixtures:
            seen |= _rules(_check(text))
        missing = self.EXPECTED - seen
        self.assertEqual(missing, set(), f"rules not covered by fixtures: {missing}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
