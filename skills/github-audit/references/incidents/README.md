# Incident note template (consumer repo)

Copy this into the **investigated repository** (e.g. `docs/incidents/<YYYY-MM-DD>-<slug>.md`).
Do **not** save live reports under this plugin skill.

```md
# <short title>

- **Date:** YYYY-MM-DD
- **Scope:** org/repo or workflow
- **Summary:** what changed or failed; actor only if confirmed in the audit log
- **Queries used:** exact read-only `gh` commands
- **Facts vs hypotheses:** separate lists
- **Root cause and fix:** SoT change and any guardrail
```
