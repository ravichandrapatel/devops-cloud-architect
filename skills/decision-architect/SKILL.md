---
name: decision-architect
description: >-
  Decision interviews, multi-session mapping, specs, and vertical tickets
  before implementation. Use for /architect. Not platform layout (/gitops)
  and not implementation (/implement).
permissions:
  - file_read
  - file_write
---

# Architect

Interviews, mapping, specs, and tickets. Load **one** reference.

| Need | Load |
|------|------|
| Interview or stress-test of a plan that already exists | [interview.md](references/interview.md) |
| Mapping, spec, or tickets | [architect.md](references/architect.md) |

Open the second file only when the interview has settled and the user asks for a spec or tickets. Do not implement from this skill.

## One delegate

Load a delegate only when that row matches. Do not load the rest.

| Skill | When |
|-------|------|
| **domain-model** | Terms or ADRs are changing |
| **primary-research** | A frontier question needs a fact from docs, an API, or the repo |
| **gitops-platform** | The decision is platform layout |

Load **gitops-platform** for a platform-layout decision, not for a product-only interview. Levels (`lite` / `full` / `ultra`) live on **intensity**; at **ultra**, challenge scope before answering.

## Commands (root)

| Command | Focus |
|---------|--------|
| `/architect` | Interview, decision map, spec, or vertical tickets |

## Validation

From this skill directory: `scripts/validate.sh` after edits.
