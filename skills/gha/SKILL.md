---
name: gha
description: >-
  Writes and reviews GitHub Actions workflows and composite actions using
  secure defaults: least-privilege permissions, SHA-pinned actions, hardened
  bash, injection-safe input mapping, YAML anchors (never merge keys), plus
  actionlint / Bandit / ShellCheck. Use when creating or editing
  .github/workflows, action.yml, reusable workflows, workflow_call, composite
  actions, or CI supply-chain security. After writes, run scripts/validate.sh
  and fix findings.
permissions:
  - file_read
  - file_write
  - shell
---

# GitHub Actions

**Write** new workflow and composite-action YAML (and remediate existing files)
so they pass this skill's validator. Authoring first; review uses the same rules.

**Rules (single source of truth):** [rules-catalog.md](rules-catalog.md) — apply every row; do not restate them elsewhere.  
**Copy-paste patterns:** [references/examples.md](references/examples.md)

Failed **run logs** or org audit-log (“who deleted this”) → `/gh-audit`, not this skill.

Checker output uses `file:line:col` with a caret under the offending token.

## Workflow

```
Task Progress:
- [ ] Step 1: Identify component type (workflow vs composite)
- [ ] Step 2: Apply rules-catalog.md (anchors, no merge keys, lint tools, …)
- [ ] Step 3: Emit YAML from skeletons; wire actionlint (+ Bandit/ShellCheck if needed)
- [ ] Step 4: Run scripts/validate.sh <files> — fix until exit 0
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
    permissions: # YAML alias perms_read
      *perms_read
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
    permissions: # YAML alias perms_read
      *perms_read
    steps:
      - uses: actions/checkout@<40-char-sha> # vX.Y.Z
      - name: Run actionlint
        uses: docker://rhysd/actionlint:1.7.7
        with:
          args: -color

  bandit:
    if: ${{ hashFiles('**/*.py') != '' }}
    runs-on: ubuntu-latest
    timeout-minutes: 10
    permissions: # YAML alias perms_read
      *perms_read
    steps:
      - uses: actions/checkout@<40-char-sha> # vX.Y.Z
      - name: Bandit
        shell: bash
        run: |
          set -euo pipefail
          python3 -u -m pip install --user bandit
          bandit -r . -x ./venv,./.venv,./node_modules

  shellcheck:
    if: ${{ hashFiles('**/*.sh') != '' }}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    permissions: # YAML alias perms_read
      *perms_read
    steps:
      - uses: actions/checkout@<40-char-sha> # vX.Y.Z
      - name: ShellCheck
        shell: bash
        run: |
          set -euo pipefail
          # shellcheck ships on ubuntu-latest
          git ls-files '*.sh' | xargs -r shellcheck
```

Pin third-party `uses:` to a 40-char SHA; prefer digest-pinned `docker://` for actionlint.

## Validation

```bash
# from plugin root — structure check (no args) or lint YAML (with paths)
./skills/gha/scripts/validate.sh
./skills/gha/scripts/validate.sh path/to/workflow.yml path/to/action.yml

actionlint path/to/workflow.yml
bandit -r path/to/script.py
shellcheck path/to/script.sh
```

Engine: `scripts/validate.sh` (`GHA_RULE_*`). Exit `0` = clean, `1` = violations.
