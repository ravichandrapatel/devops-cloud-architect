---
name: python
description: >-
  Python coding standards: exceptions, performance, asyncio, SOLID, types,
  and Pydantic. Use for /python or when writing or refactoring .py. Not the
  TDD loop (/tdd), not diff review (/review), and not IaC (/gitops,
  /terraform).
permissions:
  - file_read
  - file_write
---

# Python coding standards

Load **one** row from the table. Do not open a second rule file unless the edit crosses that rule. TDD loop stays in **tdd**. Diff review stays in **review**. IaC stays in **gitops** / **terraform**.

## Diagnose (load on demand)

| Need | Load |
|------|------|
| Swallowed `except` / silent failure | [error-no-silent-exceptions.md](references/error-no-silent-exceptions.md) |
| Loops vs comprehensions | [perf-list-comprehension.md](references/perf-list-comprehension.md) |
| Large sequences / memory | [perf-generator-expression.md](references/perf-generator-expression.md) |
| Default dict values | [perf-dict-get.md](references/perf-dict-get.md) |
| Membership tests | [perf-set-lookup.md](references/perf-set-lookup.md) |
| String building | [perf-str-join.md](references/perf-str-join.md) |
| Concurrent I/O | [async-gather.md](references/async-gather.md) |
| Background tasks | [async-create-task.md](references/async-create-task.md) |
| `async with` resources | [async-context-manager.md](references/async-context-manager.md) |
| Concurrency caps | [async-semaphore.md](references/async-semaphore.md) |
| DRY / YAGNI / KISS | [design-philosophy.md](references/design-philosophy.md) |
| One reason to change | [design-single-responsibility.md](references/design-single-responsibility.md) |
| Inject collaborators | [design-dependency-injection.md](references/design-dependency-injection.md) |
| Module-level singletons | [design-no-global-singleton.md](references/design-no-global-singleton.md) |
| Open/closed | [solid-ocp.md](references/solid-ocp.md) |
| Substitutable types | [solid-lsp.md](references/solid-lsp.md) |
| Fat interfaces | [solid-isp.md](references/solid-isp.md) |
| Side effects | [design-pure-functions.md](references/design-pure-functions.md) |
| Nested `if`s | [design-early-return.md](references/design-early-return.md) |
| Public API docs | [doc-docstring.md](references/doc-docstring.md) |
| Annotations | [doc-type-hints.md](references/doc-type-hints.md) |
| Untrusted input | [validation-pydantic.md](references/validation-pydantic.md) |
| Inheritance vs compose | [oop-composition-over-inheritance.md](references/oop-composition-over-inheritance.md) |
| Data containers | [oop-dataclass.md](references/oop-dataclass.md) |
| Structural typing | [oop-protocol.md](references/oop-protocol.md) |
| Getters | [oop-property.md](references/oop-property.md) |
| Cheat sheet | [quick-reference.md](references/quick-reference.md) |
| Red-green-refactor | **tdd** |
| Diff / audit | **review** |

## Workflow

1. Match the change to one row above; load that file.
2. Apply the rule's good example; do not swallow exceptions or add speculative types.
3. Keep **tdd** for the test loop. This skill does not replace a failing seam test.

## Commands

| Command | Focus |
|---------|--------|
| `/python` | Apply these standards while writing or reviewing `.py` |

## Validation

From this skill directory: `scripts/validate.sh` after edits.
