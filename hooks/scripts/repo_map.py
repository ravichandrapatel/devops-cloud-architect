#!/usr/bin/env python3
"""Print a compact map of what already exists in a repo: names only, one line
per folder, shared infrastructure first. Usage: repo_map.py <dir> | --self-check
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

BUDGET = int(os.environ.get("DCA_REPO_MAP_CHARS") or 2000)
MAX_FILES = 4000
MAX_BYTES = 64_000
NAMES_PER_DIR = 12
HEADER = "Repo map (what already exists; reuse it, read a file only when you need its details):"
SKIP = re.compile(
    r"(^|/)(node_modules|\.git|dist|build|out|vendor|\.?venv|__pycache__|coverage|\.next|target"
    r"|\.terraform|\.terragrunt-cache|tests?|__tests__|spec|fixtures|testdata|generated|com\.github\.copilot)(/|$)"
)
TF_OUTPUT = re.compile(r'^output\s+"([\w-]+)"', re.M)
TF_RESOURCE = re.compile(r'^resource\s+"([\w-]+)"', re.M)
CHART_NAME = re.compile(r"^name:\s*['\"]?([\w.-]+)", re.M)
ARGO_KIND = re.compile(r"^kind:\s*(ApplicationSet|Application)\s*$", re.M)
META_NAME = re.compile(r"^metadata:\s*\n(?:\s+.*\n)*?\s+name:\s*['\"]?([\w.-]+)", re.M)
CODE_NAMES = {
    ".py": re.compile(r"^(?:async\s+)?(?:def|class)\s+([A-Za-z]\w*)", re.M),
    ".go": re.compile(r"^(?:func|type)\s+(?:\([^)]*\)\s*)?([A-Z]\w*)", re.M),
    ".js": re.compile(r"^export\s+(?:default\s+)?(?:async\s+)?(?:function|class|const|let)\s+(\w+)", re.M),
}
for ext in (".ts", ".tsx", ".jsx", ".mjs"):
    CODE_NAMES[ext] = CODE_NAMES[".js"]


def list_files(root: Path) -> list[str]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "ls-files", "--cached", "--others", "--exclude-standard"],
            capture_output=True, text=True, timeout=2, check=True,
        )
        files = proc.stdout.splitlines()
    except (OSError, subprocess.SubprocessError):
        files = [
            str(Path(d, f).relative_to(root)).replace("\\", "/")
            for d, _, names in os.walk(root)
            for f in names
        ]
    return [f for f in files if not SKIP.search(f)][:MAX_FILES]


def read(root: Path, rel: str) -> str:
    try:
        with open(root / rel, encoding="utf-8", errors="ignore") as fh:
            return fh.read(MAX_BYTES)
    except OSError:
        return ""


def build(root: Path) -> str:
    groups: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for rel in list_files(root):
        path = Path(rel)
        folder = path.parent.as_posix() or "."
        name, ext = path.name, path.suffix
        if ext == ".tf":
            text = read(root, rel)
            outputs = TF_OUTPUT.findall(text)
            groups["terraform"][folder] += outputs or [f"[{r}]" for r in TF_RESOURCE.findall(text)]
        elif name == "terragrunt.hcl":
            groups["terragrunt"][path.parts[0] if len(path.parts) > 1 else "."].append(folder)
        elif name == "Chart.yaml":
            groups["helm"][folder] += CHART_NAME.findall(read(root, rel))[:1]
        elif name in ("kustomization.yaml", "kustomization.yml"):
            groups["kustomize"][folder].append("")
        elif name in ("action.yml", "action.yaml"):
            groups["actions"][folder].append("")
        elif folder == ".github/workflows" and ext in (".yml", ".yaml"):
            if "workflow_call" in read(root, rel):
                groups["reusable workflows"][folder].append(path.stem)
        elif ext in (".yml", ".yaml"):
            text = read(root, rel)
            if ARGO_KIND.search(text):
                groups["argo cd"][folder] += META_NAME.findall(text)[:1] or [path.stem]
        elif ext in CODE_NAMES:
            groups["code"][folder] += CODE_NAMES[ext].findall(read(root, rel))

    lines = [HEADER]
    for kind in ("terraform", "terragrunt", "helm", "kustomize", "argo cd", "reusable workflows", "actions", "code"):
        for folder, names in sorted(groups.get(kind, {}).items()):
            if kind == "terragrunt":
                line = f"- {folder}/ (terragrunt): {len(names)} units"
            else:
                unique = list(dict.fromkeys(n for n in names if n))
                shown = ", ".join(unique[:NAMES_PER_DIR]) + (" …" if len(unique) > NAMES_PER_DIR else "")
                if kind == "code" and not shown:
                    continue
                line = f"- {folder}/ ({kind})" + (f": {shown}" if shown else "")
            if sum(len(x) + 1 for x in lines) + len(line) > BUDGET:
                lines.append("- … (map truncated)")
                return "\n".join(lines)
            lines.append(line)
    return "\n".join(lines) if len(lines) > 1 else ""


def _self_check() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        files = {
            "modules/vpc/outputs.tf": 'output "vpc_id" {}\noutput "subnet_ids" {}\n',
            "live/prod/vpc/terragrunt.hcl": "terraform {}\n",
            "charts/api/Chart.yaml": "apiVersion: v2\nname: api\n",
            "deploy/overlays/prod/kustomization.yaml": "resources: []\n",
            "apps/api.yaml": "kind: Application\nmetadata:\n  name: api-prod\n",
            ".github/workflows/plan.yml": "on:\n  workflow_call:\n",
            "src/app/util.py": "def slugify(x):\n    return x\n",
            "tests/test_util.py": "def test_x():\n    pass\n",
        }
        for rel, body in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(body, encoding="utf-8")
        out = build(root)
        for want in ("modules/vpc/ (terraform): vpc_id, subnet_ids", "live/ (terragrunt): 1 units",
                     "charts/api/ (helm): api", "deploy/overlays/prod/ (kustomize)", "apps/ (argo cd): api-prod",
                     ".github/workflows/ (reusable workflows): plan", "src/app/ (code): slugify"):
            assert want in out, (want, out)
        assert "test_x" not in out, out
        assert out.index("terraform") < out.index("(code)"), out
    print("repo_map self-check OK")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-check":
        _self_check()
    elif len(sys.argv) > 1:
        print(build(Path(sys.argv[1])))
