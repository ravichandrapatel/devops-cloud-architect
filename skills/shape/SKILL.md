---
name: shape
description: >-
  Multi-session decision mapping, compact to-spec handoffs, and vertical
  tracer-bullet tickets. Use when requirements are ambiguous or cross-cutting;
  for /architect, /grill, /to-spec, /slice, /to-tickets; not for /grilling
  (stress-test an already-stated plan).
permissions:
  - file_read
  - file_write
---

# Shape & slice

Product and platform **shaping** before code or IaC. Deep playbook:
[references/shape.md](references/shape.md).

## Delegate skills

| Skill | When to load |
|-------|----------------|
| **grilling** | Structured decision interviews (`/grill`, frontier rounds) |
| **domain** | Ratify `GLOSSARY.md` and `docs/adr/` during interviews |
| **research** | Facts from official docs, APIs, or the repo — look those up yourself; questions are for decisions |
| **iac** | Platform/architecture scope during `/architect` |

## Intensity

Load **iac** for **lite** | **full** | **ultra** (default **full**). Ultra challenges unrequested complexity during shaping.

## Commands (root)

| Command | Focus |
|---------|--------|
| `/architect` | Decision tree + multi-session mapping |
| `/grill` | Interview before coding or IaC |
| `/to-spec` | Crisp spec from settled decisions |
| `/slice` | Vertical tracer bullets |
| `/to-tickets` | Ordered tickets with blocking edges |

## Validation

From this skill directory: `scripts/validate.sh` after edits.