# Research checklist

One-shot background research. Writes a Markdown note; does not implement.

## Sources (strict)

1. Prefer **primary** owners: official docs, source repos, RFCs, first-party APIs.
2. Reject secondary blogs/summaries unless they cite a primary you then open.
3. For cloud/K8s/IaC claims, dispatch `agents/researcher.md` and prefer the docs MCP wired in `.mcp.json`.
4. Record **version / date** when the answer depends on release trains.

## Output

- One Markdown file; cite each claim with a URL or `path:line`.
- Separate **fact** vs **inference**; mark unknowns explicitly.
- Save where the repo already keeps notes; else choose a sensible path and say where.
- Do not invent API fields, flags, or quotas — if unverified, say so.

## Handoff

Return: path to the note, 3–5 bullet findings, open questions for `/grill` or `/grilling`.
