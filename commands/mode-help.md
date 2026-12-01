---
name: mode-help
description: Quick reference for intensity levels and related commands.
---

# Intensity help

Display this card. One-shot: do **not** change mode, write flags, or persist.

## Levels

| Level | Trigger | Behavior |
|-------|---------|----------|
| **Lite** | `/lite` or `/mode lite` | Build what was asked; name the smaller option in one line |
| **Full** | `/full` or `/mode` / `/mode full` | Smallest complete change + check where logic needs one + risk closeout. Default |
| **Ultra** | `/ultra` or `/mode ultra` | Also push back on unjustified scope before building |
| **Off** | `/mode off` or say `stop` / `normal mode` | Deactivate intensity rules for the session |

Level sticks until changed or session end. Tokens/cost drop as a side effect of
writing less — there is **no token-budget setting** or host telemetry flag in
this plugin.

## Related commands

| Command | What it does |
|---------|--------------|
| `/help` | Workflow router (greenfield vs execute) |
| `/mode`, `/lite`, `/full`, `/ultra` | Set intensity (gitops) |
| `/review` | Diff review: bugs, security, load, tests, speed, lean |
| `/audit` | Same checks for the whole repo, ranked |
| `/debt` | Harvest `shortcut:` comments into a ledger |
| `/retro` | Session friction → minimal steering/CI updates |
| `/mode-help` | This card |

## Easy-to-confuse pairs

| Pair | Boundary |
|------|----------|
| `/grill` vs `/grilling` | Shape requirements first vs stress-test an existing plan |
| `/debug` vs `/triage` | App/repro fix vs live incident stabilize-first |
| `/gh-audit` vs `/review-gha` | Audit/run logs vs workflow YAML lint |
| `/sonar` vs `/mcp` | Quality gate / scanner jobs vs wiring connectors |
| `/terraform` vs `/gitops` | HCL / query / Stacks vs Terragrunt / Helm / architecture ladder |
| `/terraform` vs `/author-gha` | No CI templates in terraform; pipeline YAML is gha |

## Default level

Default = **full** when `/mode` is invoked without an argument. Session-only;
nothing in this plugin reads an env var for the default.
