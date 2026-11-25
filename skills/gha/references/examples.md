# GitHub Actions examples

Good and bad patterns for every `GHA_RULE_*` ID in [rules-catalog.md](../rules-catalog.md). Prefer the good patterns; the checker fails on the bad ones. Rule text lives only in the catalog—this file is examples only.

---

## Complete compliant workflow

```yaml
name: Compliant CI

permissions:
  contents: read

on:
  workflow_call:
    inputs:
      message:
        description: Message to echo
        required: false
        type: string
        default: hello

jobs:
  main:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd # v6.0.2

      - name: Echo input
        shell: bash
        env:
          MESSAGE: ${{ inputs.message }}
        run: |
          set -euo pipefail
          echo "Message: ${MESSAGE}"
```

## Complete compliant composite action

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
  using: composite
  steps:
    - name: Run logic
      id: main
      shell: bash
      env:
        EXAMPLE_INPUT: ${{ inputs.example_input }}
      run: |
        set -euo pipefail
        echo "example_output=${EXAMPLE_INPUT}" >> "${GITHUB_OUTPUT}"
```

---

## Permissions & runners

### GHA_RULE_1

**Good**

```yaml
permissions:
  contents: read
```

**Bad** — missing top-level `permissions:`

```yaml
on: workflow_call
jobs:
  main:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - run: |
          set -euo pipefail
          echo ok
```

**Bad** — workflow-root write scope (any key, not only `contents`)

```yaml
permissions:
  contents: write   # must not grant write at workflow root
```

```yaml
permissions:
  issues: write
```

### GHA_RULE_2

**Good**

```yaml
jobs:
  main:
    permissions:
      contents: read
```

**Bad** — job without `permissions:`

```yaml
jobs:
  main:
    runs-on: ubuntu-latest
    steps:
      - run: |
          set -euo pipefail
          echo ok
```

### GHA_RULE_3 / GHA_RULE_4

**Bad**

```yaml
permissions: write-all
```

```yaml
permissions:
  contents: write-all
```

```yaml
jobs:
  main:
    permissions: write-all
```

### GHA_RULE_5

**Good**

```yaml
jobs:
  publish:
    runs-on: ubuntu-latest
    environment: production
    permissions:
      contents: write
    steps:
      - uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd # v6.0.2
      - name: Tag
        run: |
          set -euo pipefail
          git tag v1.0.0
```

**Bad** — `contents: write` without `environment:`

```yaml
jobs:
  publish:
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - run: |
          set -euo pipefail
          echo tag
```

### GHA_RULE_6

**Good**

```yaml
permissions:
  contents: read

jobs:
  deploy:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      id-token: write
    steps:
      - uses: aws-actions/configure-aws-credentials@aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa # v4
        with:
          role-to-assume: ${{ secrets.AWS_ROLE_ARN }}
          aws-region: us-east-1
```

**Bad** — OIDC action without `id-token: write`

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - uses: aws-actions/configure-aws-credentials@aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
```

### GHA_RULE_7

**Good**

```yaml
runs-on: ubuntu-latest
# or labeled: [self-hosted, linux, x64]
```

**Bad**

```yaml
runs-on: self-hosted
```

### GHA_RULE_8

**Bad**

```yaml
on:
  pull_request_target:
    types: [opened]
```

---

## Shell, injection & supply chain

### GHA_RULE_9

**Good**

```yaml
run: |
  set -euo pipefail
  echo ok
```

**Bad**

```yaml
run: echo missing pipefail
```

### GHA_RULE_10

**Bad**

```yaml
run: |
  set -euo pipefail
  set -x
  echo debug
```

### GHA_RULE_11

**Good**

```yaml
run: |
  set -euo pipefail
  python3 -u script.py
```

```yaml
env:
  PYTHONUNBUFFERED: "1"
run: |
  set -euo pipefail
  python3 script.py
```

**Bad**

```yaml
run: |
  set -euo pipefail
  python3 script.py
```

### GHA_RULE_12

**Good**

```yaml
- uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd # v6.0.2
- uses: ./local-action
- uses: docker://alpine:3.19
- uses: my-org/gha-reusable-actions-workflows/actions/common/semver@v1
```

**Bad**

```yaml
- uses: actions/checkout@v4
- uses: actions/checkout@main
```

### GHA_RULE_13

**Bad**

```yaml
- uses: ../sibling-action
```

### GHA_RULE_14

**Good** — map via `env:`

```yaml
- name: Process
  shell: bash
  env:
    PR_TITLE: ${{ github.event.pull_request.title }}
    INPUT_ENV: ${{ inputs.environment }}
  run: |
    set -euo pipefail
    echo "Title: ${PR_TITLE}"
    echo "Env: ${INPUT_ENV}"
```

**Bad**

```yaml
run: |
  set -euo pipefail
  echo "${{ inputs.message }}"
```

```yaml
run: |
  set -euo pipefail
  echo ${inputs.message}
```

### GHA_RULE_18

**Bad** — untrusted contexts in `run:`

```yaml
run: |
  set -euo pipefail
  echo "${{ github.event.pull_request.title }}"
```

```yaml
run: |
  set -euo pipefail
  echo "${{ github.head_ref }}"
```

### GHA_RULE_15

**Bad**

```yaml
env:
  AWS_ACCESS_KEY_ID: AKIA...
  AWS_SECRET_ACCESS_KEY: secret
```

Prefer OIDC (`GHA_RULE_6` example above).

### GHA_RULE_16

**Bad** — download a remote installer and pipe it into a shell interpreter (HTTP client → pipe → `sh`/`bash`). Do not author that pattern; the checker rejects it as `GHA_RULE_16`.

```yaml
# Illustrative shape only (do not assemble the live pipe-to-shell form):
#   <http-client> <url>  <PIPE>  <shell>
run: |
  set -euo pipefail
  echo "use a package manager or a checksum-verified binary instead"
```

### GHA_RULE_17

**Bad**

```yaml
env:
  ACTIONS_ALLOW_UNSECURE_COMMANDS: true
```

### GHA_RULE_19

**Bad** — put a secret and an HTTP client invocation on the same `run:` line (e.g. Authorization header + download tool). Prefer secrets mapped via `env:` and never echo them onto the command line.

```yaml
run: |
  set -euo pipefail
  # FORBIDDEN shape: <http-client> ... secret ... <url>
  echo "do not place secrets on the same line as an HTTP client"
```

### GHA_RULE_20

**Bad**

```yaml
run: |
  set -euo pipefail
  nc 1.2.3.4 443
```

---

## Skips & meta

### GHA_RULE_21

**Good** (documented exception)

```yaml
env:
  GHA_SKIP_POLICY: GHA_RULE_5
  GHA_SKIP_REASON: "release bot; no deployable environment; see readme"

permissions:
  contents: read

jobs:
  tag:
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - run: |
          set -euo pipefail
          echo tag
```

**Bad** — skip without reason

```yaml
env:
  GHA_SKIP_POLICY: GHA_RULE_5
```

Paired skips: listing `GHA_RULE_12` or `GHA_RULE_13` suppresses both.

### GHA_RULE_22

**Bad** — invalid YAML fails with this rule (unclosed quotes, bad indentation, etc.).

---

## YAML anchors (no merge keys)

### GHA_RULE_23

**Good** — reuse mappings with anchors / aliases (permissions)

```yaml
permissions: &perms_read
  contents: read

on:
  workflow_call: {}

jobs:
  lint:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    permissions: # YAML alias perms_read
      *perms_read
    steps:
      - run: |
          set -euo pipefail
          echo lint
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    permissions: # YAML alias perms_read
      *perms_read
    steps:
      - run: |
          set -euo pipefail
          echo test
```

**Good** — reuse a whole **step** across jobs (`&step` / `*step`)

Anchor the step mapping on first use, then alias it in other `steps:` lists. List each reused step explicitly — do not splice with `<<:`.

```yaml
permissions: &perms_read
  contents: read

on:
  workflow_call: {}

jobs:
  lint:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    permissions: # YAML alias perms_read
      *perms_read
    steps:
      - &checkout
        name: Checkout
        uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd # v6.0.2

      - &setup_node
        name: Setup Node
        uses: actions/setup-node@aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa # v4
        with:
          node-version: "20"

      - name: Lint
        shell: bash
        run: |
          set -euo pipefail
          npm run lint

  test:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    permissions: # YAML alias perms_read
      *perms_read
    steps:
      - *checkout
      - *setup_node
      - name: Unit tests
        shell: bash
        run: |
          set -euo pipefail
          npm test
```

For non-trivial multi-step reuse with inputs/outputs, prefer a **composite action** (authoring defaults) over a long chain of step aliases.

**Bad** — merge key (`<<:`) on a job — rejected by GitHub Actions and by the checker

```yaml
permissions: &perms_read
  contents: read

jobs:
  main:
    runs-on: ubuntu-latest
    <<: *perms_read
    steps:
      - run: |
          set -euo pipefail
          echo ok
```

**Bad** — merge key to append steps (unsupported; use explicit `- *checkout` instead)

```yaml
jobs:
  main:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      <<: *common_steps
      - name: Extra
        run: |
          set -euo pipefail
          echo no
```

Also bad: `<<: { contents: read }` under a job or step.

### Linting (actionlint / Bandit / ShellCheck)

See **Authoring defaults** in [rules-catalog.md](../rules-catalog.md). Lint workflow skeleton: `SKILL.md`.
