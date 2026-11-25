# Vertical TDD, Simplicity Ladder & Debugging

Use this guide with `/implement`, `/tdd`, and `/debug` when writing, refactoring, or debugging application code.

## 1. Vertical TDD Loop (Red - Green - Refactor)

Execute one behavior at a time:

1. **Red (Write one failing behavioral test):**
   - Test through a real seam (public function, API route, CLI command, component user interaction, or repository boundary).
   - Assert observable outputs, state changes, or side effects, not internal method calls.
   - Run the test suite and verify the new test fails for the expected reason before writing production code.

2. **Green (Smallest complete implementation):**
   - Write only enough code to make the failing test pass while respecting all non-negotiable guardrails.
   - Apply the Simplicity Ladder strictly from top to bottom.

3. **Refactor (Clean while green):**
   - Eliminate duplication, inline unnecessary indirection, and delete dead code.
   - Re-run tests to confirm everything stays green.

## 2. Simplicity Ladder

Evaluate options in strict order and stop at the first rung that fully solves the slice:

1. **Skip it:** If a feature, config option, or edge-case hook was not requested and is not required for correctness/safety, omit it and mention it in one line.
2. **Reuse in-repo:** Search for an existing helper, hook, component, query, or pattern in the repo and follow its exact conventions.
3. **Platform or stdlib:** Use native language, runtime, SQL, or browser features unless the codebase standardizes on an internal wrapper.
4. **Installed dependency:** Use an already-installed library from `package.json`, `pyproject.toml`, `go.mod`, or `Cargo.toml`. Never install a new dependency for logic you can express cleanly in under ~20 lines.
5. **Clear one-liner:** Use a single expressive statement if a reader understands it immediately without mental parsing.
6. **Minimum working code:** Write straightforward, flat code using the data structures the platform already gives you. Avoid premature interfaces, base classes, factory wrappers, feature flags, or speculative extensibility.

**Shortcut documentation rule:** If a deliberate pragmatic shortcut has a known operational limit, mark it with a concise one-line comment: `// shortcut: <limit>, <when to upgrade>` (or `# shortcut: ...`).

## 3. Disciplined Debugging Loop (`diagnosing-bugs`)

When fixing a bug or performance regression:

1. **Reproduce:** Confirm the exact failure with a command or failing test.
2. **Minimize:** Strip away unrelated inputs or steps until you have the smallest reproduction case.
3. **Hypothesize:** State a concrete root-cause hypothesis based on code inspection, not guesswork.
4. **Instrument / Inspect:** Check logs, traces, or targeted assertions to verify the hypothesis.
5. **Grep Callers & Fix Once:** Before editing, search all callers of the affected function. Fix the root cause once in shared code rather than patching one call site.
6. **Regression Test:** Keep the minimal reproduction as an automated test so the bug cannot return.
