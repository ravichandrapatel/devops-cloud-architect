---
name: shape
description: >-
  Multi-session decision mapping, compact specs, and vertical tracer-bullet
  tickets. Use for /architect, /grill, /slice, /to-spec, and /to-tickets.
  Not stress-testing a stated plan (/grilling) and not implementation (/tdd).
permissions:
  - file_read
  - file_write
---

# Shape & slice

Product and platform **shaping** before code or IaC. Load
[references/shape.md](references/shape.md) only. Load **one** delegate from
the table when that row matches. Do not load grilling, domain, research,
and gitops together.

## Delegate skills

| Skill | When to load |
|-------|----------------|
| **grilling** | Structured decision interviews (`/grill`, frontier rounds) |
| **domain** | Ratify `GLOSSARY.md` and `docs/adr/` during interviews |
| **research** | Facts from official docs, APIs, or the repo — look those up yourself; questions are for decisions |
| **gitops** | Platform/architecture scope during `/architect` |

## Intensity

Load **gitops** for **lite** | **full** | **ultra** (default **full**). Ultra challenges unrequested complexity during shaping.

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