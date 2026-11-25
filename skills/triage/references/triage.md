# Production Incident & Infrastructure Troubleshooting

Use this reference with `/triage` when diagnosing outages, degraded services, CI/CD failures, or cluster/network anomalies.

## 1. Triage Order: Stabilize First, Diagnose Second

Never delay service recovery to satisfy curiosity:

1. **Assess user blast radius:** Identify affected tenants, regions, endpoints, and data-integrity exposure.
2. **Mitigate immediately if production is bleeding:**
   - Roll back the latest deployment or GitOps revision.
   - Shift traffic away from degraded zones/cells or scale out healthy replicas.
   - Disable failing non-critical feature flags or background consumers.
3. **Preserve forensic evidence before recycling:** Capture pod logs (`--previous`), events, thread/heap dumps, packet captures, or `terraform plan` drift output before terminating failing workloads.

## 2. Five-Layer Fault Isolation Matrix

Narrow the failure domain systematically instead of guessing:

1. **Change & Drift Correlation (Highest probability):**
   - Check recent commits, GitOps sync history, Helm releases, secret rotations, cert expirations, and out-of-band console changes (`terraform plan -refresh-only`).
2. **Control Plane & Scheduling:**
   - Inspect node readiness, kube-apiserver/scheduler health, quota limits, autoscaler events, and cloud service health advisories.
3. **L4 / L7 Network & Edge Path:**
   - Trace DNS -> CDN/WAF -> Load Balancer -> Ingress/Gateway -> CNI/Service Mesh -> Pod.
   - Check security groups, NACLs, NetworkPolicies, Cilium/Hubble flow drops, TLS handshake/SNI mismatches, and upstream connection timeouts.
4. **Identity, secrets, and access control:**
   - Verify OIDC token audience/issuer claims, IAM/RBAC policy denials, Vault lease/token expiry, and mounted secret checksums.
5. **Workload & Dependency Saturation:**
   - Check CPU throttling, OOMKills, ephemeral disk exhaustion, DB connection pool saturation, lock contention, and downstream retry storms.

## 3. Root-Cause Fix & Anti-Regression Loop

Once the root cause is confirmed with concrete evidence:

1. **Grep all environments and callers:** Check whether the same misconfiguration, timeout, or missing limit exists in other clusters, cells, or modules.
2. **Fix once in the source of truth:** Apply the minimal fix in IaC, Helm/Kustomize templates, or application code. Reconcile any temporary emergency mitigation so zero drift remains.
3. **Add a durable guardrail:**
   - Add a shift-left policy/lint rule or `tftest` case so the misconfiguration fails in CI before deploy.
   - Add or tune a symptom-based alert/SLO burn check if detection lagged behind impact.
   - Run `/retro` to update runbooks, `AGENTS.md`, or `GLOSSARY.md` with what tripped up the investigation.
