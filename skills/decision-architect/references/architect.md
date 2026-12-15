# Decision mapping, specs, and vertical slices

Use this guide with `/architect` when requirements are open-ended, cross-cutting, or multi-session. Interview rounds live in [interview.md](interview.md). Load that file only while interviewing.

## 1. Multi-session decision mapping

When a task is too large for a single session or has major architectural unknowns:

1. Identify the destination outcome and list all unresolved architectural or product decisions.
2. Order decisions as a dependency tree where upstream choices constrain downstream ones.
3. Resolve the highest-leverage upstream decision first before exploring downstream details.
4. Keep a living decision log (in the issue tracker, `PLAN.md`, or ADRs) so future sessions resume without re-litigating settled choices.

## 2. Interview rules

Round mechanics live in [interview.md](interview.md). Apply these rules while that file is loaded:

1. **Read existing context first:** Check `GLOSSARY.md`, `AGENTS.md`, repo steering docs, `README.md`, and relevant source files—and dispatch **primary-research** (`agents/researcher.md`) for doc/API facts. Look-ups are your job; questions are for decisions.
2. **Walk the decision tree:** Ask the unblocked frontier in one round, keeping questions focused on shaping boundaries and goals.
3. **Challenge bloat (Ultra-mode lens):** Flag any requirement that adds complexity without clear payoff and propose dropping or deferring it.
4. **Ratify domain language:** If the discussion introduces or clarifies core domain terms, load **domain-model** and propose exact updates to `GLOSSARY.md` (or an ADR in `docs/adr/`).

## 3. Spec

Synthesize settled interview answers into a compact spec containing only:

- **Problem & Goal:** 2 to 3 sentences on why this exists and what success looks like.
- **Domain Terms:** New or updated terms aligned with `GLOSSARY.md`.
- **Behavioral Requirements:** Concrete inputs, outputs, state transitions, and edge cases.
- **Explicit Non-Goals:** Features and flexibility intentionally excluded.
- **Verification Criteria:** How tests and reviewers will prove the spec is met.

## 4. Vertical tickets

Break the spec into small, independently shippable slices:

- **Vertical over horizontal:** Every slice must deliver a thin, working end-to-end path through the real layers, never an isolated database-only or UI-only task.
- **Explicit blocking edges:** State which slice blocks which (`Slice 2 blocked by Slice 1`) so work executes in safe dependency order.
- **Test seam per slice:** Name the exact behavioral seam where the test for that slice will be written.
- **Smallest viable first slice:** Slice 1 should prove the riskiest integration seam with minimal surface area.
