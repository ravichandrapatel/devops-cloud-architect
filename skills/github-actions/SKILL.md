---
name: github-actions
description: >-
  Writes and reviews GitHub Actions workflows and composite actions using
  secure defaults: least-privilege permissions, SHA-pinned actions, hardened
  bash, injection-safe input mapping, YAML anchors (never merge keys), plus
  actionlint / Bandit / ShellCheck. Use when creating or editing
  .github/workflows, action.yml, reusable workflows, workflow_call, composite
  actions, or CI supply-chain security. After writes or edits, fix findings
  from hooks/check_gha.py and the linters.
---

# GitHub Actions

**Write** new workflow and composite-action YAML (and remediate existing files) so they pass `hooks/check_gha.py`. Authoring first; review uses the same rules.

**Rules (single source of truth):** [rules-catalog.md](rules-catalog.md) — apply every row; do not restate them in other files.  
**Copy-paste patterns:** [examples.md](examples.md)

Checker output uses `file:line:col` with a caret under the offending token.

## Workflow

```
Task Progress:
- [ ] Step 1: Identify component type (workflow vs composite)
- [ ] Step 2: Apply rules-catalog.md (anchors, no merge keys, lint tools, …)
- [ ] Step 3: Emit YAML from skeletons; wire actionlint (+ Bandit/ShellCheck if needed)
- [ ] Step 4: Run check_gha.py and catalog linters — fix all violations
```

## Composite action skeleton

```yaml
name: 'My Action'
description: 'Short description'
inputs:
  example_input:
    description: 'Example input'
    required: true
outputs:
  example_output:
    description: 'Example output'
    value: ${{ steps.main.outputs.example_output }}

runs:
  using: 'composite'
  steps:
    - name: Run logic
      id: main
      shell: bash
      env:
        EXAMPLE_INPUT: ${{ inputs.example_input }}
      run: |
        set -euo pipefail
        echo "example_output=done" >> "${GITHUB_OUTPUT}"
```

## Workflow skeleton

```yaml
name: My Workflow

permissions: &perms_read
  contents: read

on:
  workflow_call:
    inputs:
      message:
        description: 'Message to echo'
        required: false
        type: string
        default: 'hello'

jobs:
  main:
    name: Main job
    runs-on: ubuntu-latest
    timeout-minutes: 10
    permissions: *perms_read
    steps:
      - name: Checkout
        uses: actions/checkout@<40-char-sha> # vX.Y.Z

      - name: Echo
        shell: bash
        env:
          MESSAGE: ${{ inputs.message }}
        run: |
          set -euo pipefail
          echo "Message: ${MESSAGE}"
```

Do **not** write `<<: *perms_read` — that is a merge key and fails on GitHub.

## Lint workflow skeleton (CI)

Include (or extend) a lint workflow so every PR runs actionlint on workflows, plus Bandit/ShellCheck when those file types exist:

```yaml
name: Lint Actions and scripts

permissions: &perms_read
  contents: read

on:
  pull_request:
  push:
    paths:
      - '.github/workflows/**'
      - '.github/actions/**'
      - '**/*.py'
      - '**/*.sh'

jobs:
  actionlint:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    permissions: *perms_read
    steps:
      - uses: actions/checkout@<40-char-sha> # vX.Y.Z
      # Prefer image digest pin in production (docker://…@sha256:…)
      - name: Run actionlint
        uses: docker://rhysd/actionlint:1.7.7
        with:
          args: -color

  bandit:
    if: ${{ hashFiles('**/*.py') != '' }}
    runs-on: ubuntu-latest
    timeout-minutes: 10
    permissions: *perms_read
    steps:
      - uses: actions/checkout@<40-char-sha> # vX.Y.Z
      - name: Bandit
        shell: bash
        run: |
          set -euo pipefail
          python3 -m pip install --user bandit
          bandit -r . -x ./venv,./.venv,./node_modules

  shellcheck:
    if: ${{ hashFiles('**/*.sh') != '' }}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    permissions: *perms_read
    steps:
      - uses: actions/checkout@<40-char-sha> # vX.Y.Z
      - name: ShellCheck
        shell: bash
        run: |
          set -euo pipefail
          sudo apt-get update
          sudo apt-get install -y shellcheck
          git ls-files '*.sh' | xargs -r shellcheck
```

Pin `actions/checkout` (and any other `uses:`) to a 40-char SHA; prefer a digest-pinned `docker://` image for actionlint.

## Validation

```bash
python3 hooks/check_gha.py path/to/workflow.yml path/to/action.yml
actionlint path/to/workflow.yml   # all workflows
bandit -r path/to/script.py       # when Python is involved
shellcheck path/to/script.sh      # when shell scripts are involved
```

If your host supports post-edit hooks (for example Cursor `hooks/hooks.json`), the checker can run automatically after YAML edits and inject findings as follow-up context—fix them before finishing. On any other agent, run the CLI yourself after edits.

Exit code `0` = clean, `1` = violations (CLI mode).

**Install:** https://github.com/ravichandrapatel/github-actions-skill — copy files for your agent; see [INSTALL.md](../../INSTALL.md).
