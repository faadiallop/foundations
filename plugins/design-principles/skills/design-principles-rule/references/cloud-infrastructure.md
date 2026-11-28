Last refreshed: 2026-11-27

# Cloud and infrastructure design principles

Scope: cloud architecture across providers — the well-architected pillars, reliability, security, cost, performance, operations, sustainability.
All three big frameworks share six concerns: operational excellence, security, reliability, cost, performance, sustainability (Azure lists five pillars, with no separate sustainability pillar; Google's security pillar is "Security, privacy, and compliance").
Small projects: starred (*) items are the minimum; prefer managed services and a single region, and skip multi-region, chaos testing and formal reviews until the stakes justify them.

## General design

- * Design for business requirements first: agree what "good enough" means (users, load, recovery targets, budget) — Azure WAF; avoids guesswork and over-engineering.
- * Keep it simple; add a component only if it serves a business goal — Azure WAF "keep it simple"; every critical component is a point of failure.
- * Prefer fully managed services and platform features over self-built ones — Google Cloud WAF and Azure WAF; less to operate and patch.
- Decouple components and keep services stateless — Google Cloud WAF core principles; enables independent scaling and fault isolation.
- Design for change; make decisions reversible where possible — AWS WAF (2026) evolutionary architecture and Google "design for change".
- Document the architecture and record decisions in lightweight ADRs — AWS WAF and Google WAF; preserves context and avoids repeated debates.
- Weigh trade-offs between pillars explicitly (e.g. redundancy costs money) — each Azure pillar publishes its trade-offs; no design maximises all of them.
- Review architecture at milestones as a conversation, not an audit — AWS WAF.

## Reliability

- * Expect failure: identify failure points on critical user flows and their blast radius — Azure WAF "design for resilience".
- Set reliability targets per critical user flow, not one generic uptime figure — Azure WAF; makes targets meaningful and achievable.
- * Define recovery targets (RTO/RPO) and take backups that are immutable and consistent — Azure WAF "design for recovery".
- * Test restores and recovery plans by drill; an untested backup is a hope — Azure WAF.
- Separate critical-path components from those that can degrade gracefully — spend resilience where it matters.
- Add redundancy across zones (and regions only when the requirement justifies it) — removes single points of failure.
- Isolate faults (timeouts, retries with backoff, circuit breakers, bulkheads) — stops cascading failures.
- Scale out horizontally and build self-healing — Azure WAF performance and reliability; handles spikes and replaces bad instances.
- Use SLOs and error budgets rather than chasing 100% — Google SRE book.
- Simulate failures in pre-production (and production when mature) — Azure WAF "design for operations"; sets realistic recovery expectations.

## Security

- * Apply least privilege to people, services and pipelines — common to all three frameworks; limits blast radius.
- * Keep secrets in a managed secret store; never in code or images.
- * Encrypt data in transit and at rest; use provider-managed keys unless you need control — protects confidentiality and integrity.
- Enforce guardrails preventively (organisation policies, permission boundaries, config rules) — AWS WAF 2026: prevent non-compliant deployments rather than detect them later.
- Layer defences (network segmentation, identity, app-level checks) — defence in depth; one control failing is not a breach.
- Log and monitor security events centrally and have an incident response plan — AWS security pillar: detect and respond.

## Cost (FinOps)

- * Set a budget and billing alerts from day one — cheapest guard against runaway spend.
- * Tag or label resources by owner/product/environment — FinOps "data quality"; you cannot manage cost you cannot attribute.
- Make engineers owners of the cost of what they build — FinOps "ownership".
- Judge spend by business value and unit economics (cost per user, per transaction), not totals alone — FinOps "business value".
- Exploit the variable cost model: right-size, autoscale, shut down idle and non-prod resources — FinOps "variable cost model"; AWS "remove cost that no longer earns its place".
- Centralise rate optimisation (commitments, reservations, savings plans) once usage is steady — FinOps "central enablement".
- Collaborate across finance, engineering and product on cost decisions — FinOps "collaboration".
- Small projects: free tiers, budget alert, and deleting what you don't use cover most of it.

## Performance efficiency

- Choose resource types matched to the workload and revisit as demand changes — AWS performance pillar.
- Load-test early and often; monitor the health of the solution — Azure WAF performance pillar.
- Scale horizontally rather than up — Azure WAF; also aids reliability.
- Use caching and CDNs close to users where latency matters.

## Operational excellence

- * Define all infrastructure as code and deploy through a pipeline — AWS and Azure WAF; repeatable, reviewable, testable.
- Use safe deployment practices (small changes, progressive rollout, fast rollback) — Azure WAF operational excellence.
- Build observability that correlates telemetry across components and user flows — Azure WAF; you must know that, when and why something failed.
- Alert on actionable, prioritised conditions only — Azure WAF and SRE book; avoids alert fatigue.
- Automate routine operations and learn from every incident — Azure WAF; reduces human error.
- Establish account/organisation foundations once (identity, billing, logging, guardrails) so each workload inherits them — AWS WAF 2026 "Cloud Foundations".

## Sustainability

- Reduce energy and resources consumed: right-size, scale to zero when idle, delete unused data — AWS sustainability pillar.
- Choose regions and managed services with efficiency in mind where requirements allow — efficiency usually lowers cost too.

## Changed since last refresh

First version of this file (no previous refresh).
Notable recent changes: AWS released a major Well-Architected update on 16 Nov 2026 — six pillar whitepapers merged into one document, best practices rewritten into a standard template and grouped into "capabilities", new "Cloud Foundations" (org-level) and "Cloud Workloads" (per-workload) areas (previous version v13, 6 Nov 2024). Google's framework (now at docs.cloud.google.com) has six pillars plus AI/ML and financial-services perspectives. FinOps now applies across technology categories (AI, SaaS, data platforms, private cloud, licences), not only public cloud.

## Sources

- https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html (fetched 2026-11-27)
- https://docs.aws.amazon.com/wellarchitected/latest/framework/workloads.html (fetched 2026-11-27)
- https://docs.aws.amazon.com/wellarchitected/latest/framework/release-notes.html (fetched 2026-11-27)
- https://learn.microsoft.com/en-us/azure/well-architected/pillars (fetched 2026-11-27)
- https://learn.microsoft.com/en-us/azure/well-architected/reliability/principles (fetched 2026-11-27)
- https://docs.cloud.google.com/architecture/framework (fetched 2026-11-27)
- https://www.finops.org/framework/principles/ (fetched 2026-11-27)
- https://www.finops.org/framework/ (fetched 2026-11-27)
- https://sre.google/sre-book/service-level-objectives/ (fetched 2026-11-27)
- https://sre.google/sre-book/monitoring-distributed-systems/ (fetched 2026-11-27)
- Note: items without a named source (encryption, fault-isolation patterns, caching/CDN, region choice) are standard practice not re-verified against a fetched page this refresh.
