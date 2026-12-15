# Dual-Lens Code Review, Repo Audit, Debt & Retro

Use when reviewing diffs, auditing repositories, harvesting deferred
`shortcut:` markers, or improving the agent environment after a session.

**Note:** Intensity modes reduce code and tokens as a *side effect* of
shipping only what the task needs. There is no token-budget or telemetry knob in
this plugin.

## 1. Diff review (`/review`)

Review like the engineer who gets paged when it breaks. Order: correct →
safe → holds under load → tested → fast → lean. Report only; change no code.

### Understand first

- Scope: what the user names (`uncommitted`, `staged`, `branch`, a PR link,
  or files). Default: uncommitted changes, else the last commit.
- Read the diff, then callers of every changed function, callees, tests, README.
- Trace the real flow: data in → store → out. Grep callers when signatures
  or behavior change.
- Infer expected load from README / deploy config; state the assumption.

### Look for (priority)

1. **Bug** — wrong result, crash, edge cases (empty/zero/last/rounding/TZ),
   callers broken by the change, fix in one caller while shared code stays wrong
2. **Risk** — injection, weak randomness, secrets, missing input checks,
   data loss (swallowed errors, wrong write order, no transaction)
3. **Scale** — check-then-write races, duplicated work per process, unbounded
   memory/lists, N+1 / O(n²), per-process state that must be shared
4. **Missing test** — risky new logic (branch, parser, money, security, writes,
   bug fix) with no test that fails when it breaks — one good test, not coverage
5. **Speed** — big slowdowns are findings; micro-wins are suggestions
6. **Lean** — delete dead/speculative code; reuse in-repo helpers; prefer
   stdlib/platform over new deps; yagni abstractions; merge near-copies;
   split mixed jobs (by job, never by line count)

### Check before reporting

- Every finding needs a concrete case. No case → no finding.
- Confirm the caller exists, the empty path is real, unused code is unused.
- A `shortcut: <limit>, <when to upgrade>` marker is a decision, not a finding,
  unless expected load already crosses the limit.
- Smallest fix; prefer deletes. No style taste, no vague “consider”.

### Output

Start with `What this change does:` (2–3 sentences).

Findings in three groups (skip empty); number across groups so the user can
say “fix 2 and 5”. Cap at **10** high-signal findings.

- **Must fix:** bug, security, data loss, breaks at expected load
- **Should fix:** risky untested logic, real slowness, duplication, mixed jobs,
  code that should not exist
- **Nice to have:** small speed-ups, shorter forms

Each finding has all four parts:

```
N. **Title** (`path:Lstart-end`)
   - **What this is:** …
   - **Problem:** …
   - **Fix:** …
   - **If we skip it:** …
```

End with:

- `Verdict: Ship.` or `Verdict: fix N and M first.`
- `Lean: -N lines possible.` when lean findings exist
- `Not checked:` one line if something mattered and you could not verify

Nothing found: `What this change does:`, then `Looks good. Ship.` and one
line on what you checked.

## 2. Whole-repo audit (`/audit`)

Same priority and finding format as `/review`, scoped to the named folder /
package / whole repo (default: whole repo). One-shot; changes no code.

### Map first

- README, deploy/build config, dependencies, entry points, tests
- Expected load (state the assumption)
- Main flows end-to-end (user input, money, auth, writes, jobs, shared state)
- Large repos: go deep where mistakes cost most; say what you did not read

### Extra lean / structure checks

- Domain alignment vs `GLOSSARY.md` when present
- Shallow modules where callers must know internals
- At most **20** findings; if smaller ones were dropped, say how many

End with:

- `Verdict:` healthy, or what to fix first
- `Lean: -N lines, -M dependencies possible.` when lean findings exist
- `Not checked:` unread / unrun parts

## 3. Shortcut debt (`/debt`)

Harvest deliberate deferrals into a ledger. Reads only; changes nothing
unless the user asks to write a file (e.g. `SHORTCUT-DEBT.md`).

### Scan

```bash
git grep --exclude-standard -nE '(#|//|/[*]) ?(shortcut|ponytail):'
```

Skip `.git` and gitignored paths. If the user names another marker
(`/debt TODO`), grep that instead. Skip non-deferral hits (e.g. keyboard
shortcut notes).

### Output

One row per marker, grouped by file:

`path:line — ceiling: … — upgrade: …`

Tag `no-trigger` when the comment names no upgrade path. End with
`N markers, M with no trigger.` or `No shortcut debt. Clean ledger.`

## 4. Session retro (`/retro`)

After a non-trivial session or on `/retro`:

1. Name friction, wrong assumptions, or manual corrections
2. Propose minimal prevention updates, worst first:
   - Automated checks (lint, types, tests, CI gates)
   - Repo steering (`AGENTS.md`, `GLOSSARY.md`)
   - Reusable skills or scripts

## 5. Intensity help (`/mode-help`)

One-shot card: levels, related commands, deactivate. Do not change mode or
persist anything. See `commands/mode-help.md`.

## 6. Mandatory reply closeout

End every coding, debugging, or review response with **1–2 lines**:

- **Skipped / Unchecked:** left out, deferred, or not verified
- **Risk to Watch:** the single most important operational risk
