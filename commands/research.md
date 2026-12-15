---
name: research
description: Delegate primary-source research to a background investigation.
---

# Research

1. Load **primary-research** (`skills/primary-research/SKILL.md`) and dispatch `agents/researcher.md`.
2. Prefer docs MCP in `.mcp.json` (`terraform`, `aws-knowledge`, `azure-docs`, `gcp-docs`, **flux-schema-catalog**, **terragrunt-docs**). CRDs: `get_schema`. Terragrunt: `search_docs` / `lookup_reference`. Quality gates use **sonar-triage** / `/sonar`, not researcher.
3. Investigate against official docs, specs, APIs, and source — not secondary summaries.
4. Write findings to Markdown in the repo’s usual notes location; cite sources.
5. Return to **decision-architect** (`/architect`) when research unblocks a decision.