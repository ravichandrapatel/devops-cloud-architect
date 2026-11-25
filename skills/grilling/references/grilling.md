# Grilling patterns

Frontier-round interviews. Decisions are the user's; facts are yours.

## Question patterns (pick what the frontier needs)

- **Goal / non-goal** — what success excludes
- **Constraint** — compliance, SLO, budget, team size, freeze windows
- **Interface** — who calls whom; sync vs async; ownership of the contract
- **Failure** — blast radius, rollback, data loss tolerance
- **Scale** — expected load now vs 10×; single-tenant vs multi
- **Ops** — who is on-call; which env is source of truth
- **Cut** — what ships later; what gets a `shortcut:` if deferred

## Round rules

1. Ask every frontier question in one round (numbered + recommended answer).
2. “Yes” must mean “accept the recommendation”.
3. Never ask for a look-up; dispatch **research** (or tools) instead.
4. Recompute frontier after answers; stop when empty; wait for confirm before acting.

## `/grill` vs `/grilling`

| Command | When |
|---------|------|
| `/grill` | Ambiguous requirements → shaping / spec / tickets |
| `/grilling` | Existing plan/ADR → stress-test only |
