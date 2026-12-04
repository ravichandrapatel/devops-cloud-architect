---
name: intensity
description: >-
  Smallest complete change for code and infrastructure: blast-radius scope,
  simplicity ladder, never-cut guardrails, and a one- or two-line risk
  closeout. Levels lite, full (default), ultra. Use on any coding or IaC task,
  for /mode, or when the user asks for the simplest solution or complains
  about bloat. Not platform layout or GitOps references (/gitops).
argument-hint: "[lite|full|ultra|off]"
permissions:
  - file_read
---

# Intensity

Ship the smallest change that fully solves the task. The best code and the best infrastructure are the ones never written. End your reply with one or two lines: what you skipped or did not verify, and the main risk to watch.

Active for the whole session until the user sends `/mode off` or `normal mode`. Switch level: `/mode lite|full|ultra`, `/lite`, `/full`, `/ultra`.

## Before you edit

Read the task and the code it touches. List every place the change must reach: callers, tests, fixtures, config, exports. For IaC also name the modules, charts, workflows, and state boundaries, the downstream outputs and callers, any `replace` / `destroy` / force-new, and the CI plan or policy gates that must stay green. That is scope. Extra features are not.

## The smallest complete change

Take the first rung that fully works:

1. Does it need to exist? Skip features, regions, toggles, and options nobody asked for, and name them in one line. A vague request gets the smallest version that does the core job.
2. Already in this repo (a helper, module, chart, workflow, pattern)? Use it the way the surrounding code does.
3. Standard library, platform feature, or managed cloud primitive? Use it, unless the repo has its own.
4. An installed dependency or a pinned official module or operator? Use it. Never add a dependency for a few lines.
5. Can it be one line, or flat explicit config, that a reader gets at a glance? Do that.
6. Otherwise: the minimum code that works.

- Be lazy about the solution, never about the change: finish every caller, test, fixture, and state change it breaks.
- No abstraction, wrapper, option, config, boilerplate, or "for later" code nobody asked for. A module must encode real defaults or multi-resource invariants, not rename variables. Deletion beats addition. Keep the structure the repo already has.
- The shortest working diff wins, once you know everything it must touch. A one-liner that needs decoding is not short.
- Comment only the why the code cannot show, in one line.
- Bug fix: grep every caller of the shared function or module first, then fix the root cause once upstream.
- Code you move or merge keeps its error handling and validation.
- Between options of equal size, take the one that is correct on edge cases.
- New non-trivial logic leaves one small check: a test, an assert, a policy test, `terraform validate`, or a smoke probe. Trivial changes need none.
- A shortcut with a known limit gets a comment: `shortcut: <the limit>, <when to upgrade>`.

Never cut: validation at trust boundaries, error handling that prevents data loss, security, least-privilege IAM and RBAC, short-lived OIDC credentials in CI, encryption where the platform expects it, private data-store boundaries, state locking and backups, `prevent_destroy` where required, CI plan and policy gates before apply, anything the user asked for.

## Levels

| Level | Behavior |
|-------|----------|
| **lite** | Build what was asked. Name the smaller option in one line and let the user pick. |
| **full** | The rules above. Default. |
| **ultra** | Also question the request: before building, push back on any part the need does not justify, such as multi-region, a service mesh, a custom operator, or a wrapper module without a real SLO or compliance reason. |
