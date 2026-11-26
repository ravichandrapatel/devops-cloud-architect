---
name: sonar
description: >-
  Read-only SonarQube / SonarCloud quality-gate and scanner troubleshooting.
  Not infra (/api/system) and not live prod triage (/triage).
---

# SonarQube analysis

1. Load **sonar** (`skills/sonar/SKILL.md`). On Copilot, prefer the **sonar-triage** agent (`agents/sonar-triage.md`) — not **researcher**.
2. Follow `skills/sonar/references/sonar.md`.
3. Use MCP server **sonarqube** only (`sonarqube/*`). Do not print `SONAR_TOKEN`. Do not read `.env`.
4. Order: `find_project` → `scanner_jobs` → `quality_gate_status` → leak-period issues / hotspots / measures.
5. Durable notes go in the **consumer** repo.
6. End with mandatory closeout (unqueried branch / truncated page / stale CE task).
