# Shaping, Grilling & Vertical Slicing

Use this guide with `/architect`, `/grill`, `/to-spec`, `/slice`, and `/to-tickets` when requirements are open-ended, cross-cutting, or multi-session.

## 1. Multi-Session Decision Mapping

When a task is too large for a single session or has major architectural unknowns:

1. Identify the destination outcome and list all unresolved architectural or product decisions.
2. Order decisions as a dependency tree where upstream choices constrain downstream ones.
3. Resolve the highest-leverage upstream decision first before exploring downstream details.
4. Keep a living decision log (in the issue tracker, `PLAN.md`, or ADRs) so future sessions resume without re-litigating settled choices.

## 2. Structured Decision Interview

Use **grilling** for round mechanics and question format (`❓ **Q1** ... ➡️`), applied through these shaping rules:

1. **Read existing context first:** Check `GLOSSARY.md`, `AGENTS.md`, repo steering docs, `README.md`, and relevant source files—and dispatch **research** (`agents/researcher.md`) for doc/API facts. Look-ups are your job; questions are for decisions.
2. **Walk the decision tree:** Ask the unblocked frontier in one round, keeping questions focused on shaping boundaries and goals.
3. **Challenge bloat (Ultra-mode lens):** Flag any requirement that adds complexity without clear payoff and propose dropping or deferring it.
4. **Ratify domain language:** If the discussion introduces or clarifies core domain terms, load **domain** and propose exact updates to `GLOSSARY.md` (or an ADR in `docs/adr/`).

## 3. To-Spec (Crisp Specification)

Synthesize settled interview answers into a compact spec containing only:

- **Problem & Goal:** 2 to 3 sentences on why this exists and what success looks like.
- **Domain Terms:** New or updated terms aligned with `GLOSSARY.md`.
- **Behavioral Requirements:** Concrete inputs, outputs, state transitions, and edge cases.
- **Explicit Non-Goals:** Features and flexibility intentionally excluded.
- **Verification Criteria:** How tests and reviewers will prove the spec is met.

## 4. To-Tickets (Vertical Tracer-Bullet Slicing)

Break the spec into small, independently shippable slices:

- **Vertical over horizontal:** Every slice must deliver a thin, working end-to-end path (tracer bullet) through the real layers, never an isolated database-only or UI-only task.
- **Explicit blocking edges:** State which slice blocks which (`Slice 2 blocked by Slice 1`) so work executes in safe dependency order.
- **Test seam per slice:** Name the exact behavioral seam where the Red test will be written for each slice.
- **Smallest viable first slice:** Slice 1 should prove the riskiest integration seam with minimal surface area.
