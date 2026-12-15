# Frontier-round interviews

Decisions are the user's. Facts are yours. Load this file when `/architect` is an interview. Do not open [architect.md](architect.md) unless the user then asks for a spec or tickets.

If a plan, ADR, or decision already exists, stress-test it. If requirements are still open, interview them. Do not implement from this file.

## Round protocol

Map the work as a **design tree**. The **frontier** is every decision whose prerequisites are already settled. Ask the whole frontier in one round: number each question and give a recommended answer. Then wait.

```
❓ **Q1** - **<question title>**: <question body>

➡️ <your recommended answer>
```

Word each question so "yes" accepts the recommendation.

Settled answers push the frontier outward. A question that depends on another question still open in this round belongs to a later round. Stop when the frontier is empty. Do not act until the user confirms a shared understanding.

Look up facts yourself. Dispatch **primary-research** for docs, APIs, or the repo. A running look-up blocks only the questions downstream of it.

## Question patterns

Pick what the frontier needs:

- **Goal / non-goal** — what success excludes
- **Constraint** — compliance, SLO, budget, team size, freeze windows
- **Interface** — who calls whom; sync vs async; who owns the contract
- **Failure** — blast radius, rollback, data-loss tolerance
- **Scale** — load now vs 10×; single-tenant vs multi
- **Ops** — who is on call; which environment is source of truth
- **Cut** — what ships later; what gets a `shortcut:` if deferred
