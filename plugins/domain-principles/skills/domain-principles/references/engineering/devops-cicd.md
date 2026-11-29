Last refreshed: 2026-11-27

# CI/CD and DevOps design principles

Scope: pipelines, infrastructure as code, deployment and rollback, secrets, observability, delivery metrics, app design for cloud platforms.
Small projects: the starred (*) items are the minimum worth doing even for a solo or hobby project; the rest scale up with team size and risk.

## Version control and integration

- * Keep everything in version control (app code, config templates, infra, pipeline definitions, DB migrations) — DORA lists version control as a core capability; anything outside it cannot be reproduced or reviewed.
- * Keep one codebase per app, deployed to many environments — Twelve-Factor I; forks per environment drift apart.
- Use trunk-based development with short-lived branches — DORA capability; long branches delay integration and hide conflicts.
- * Integrate small changes often and run CI on every change — DORA "continuous integration" and "working in small batches"; small batches fail small and are easy to roll back.
- Make the pipeline the only route to production — no hand-edited servers means every change is tested and traceable.
- Streamline change approval (peer review plus automated checks over external boards) — DORA capability; heavyweight approval slows delivery without improving stability.

## Build and test

- * Build once, promote the same artifact through every environment — Twelve-Factor V (build, release, run kept separate); what you tested is what you ship.
- * Declare and pin all dependencies explicitly; never rely on system-wide packages — Twelve-Factor II; builds stay reproducible.
- * Run fast tests first and fail early — fast feedback is the point of CI; slow pipelines get bypassed.
- Automate tests at several levels (unit, integration, a few end-to-end) and keep them reliable — DORA "test automation"; flaky tests erode trust in the pipeline.
- Manage test data deliberately (seeded, anonymised, reproducible) — DORA "test data management".
- Version database schema changes as migrations run by the pipeline — DORA "database change management"; schema drift is a common cause of failed deploys.
- Generate build provenance and verify it before deploy when supply-chain risk matters — SLSA v1.2 Build L1 (provenance exists), L2 (hosted build signs it), L3 (hardened, isolated build); L1-L2 are cheap on hosted CI.
- Scan dependencies and secrets in CI — DORA "pervasive security"; catch issues where they are cheapest to fix.

## Deployment and release

- * Automate deployment end to end, with one command or merge — DORA "deployment automation"; manual steps are where errors creep in.
- * Make rollback fast and rehearsed (keep the previous artifact, reversible migrations) — failed deployment recovery time is a headline DORA metric.
- Separate deploy from release with feature flags, canaries or blue-green — AWS WAF evolutionary-architecture guidance; limits blast radius.
- Prefer backward-compatible changes (expand then contract for schemas and APIs) — lets old and new versions run side by side during rollout.
- Use GitOps for declarative platforms (e.g. Kubernetes): desired state declarative, versioned and immutable, pulled automatically, continuously reconciled — OpenGitOps v1.0.0 principles; drift is detected and corrected.
- Keep dev, staging and prod as similar as possible (tools, backing services, time gap) — Twelve-Factor X; "works in staging" should mean something.
- Treat processes as disposable: fast start, graceful shutdown — Twelve-Factor IX; enables safe rolling deploys and scaling.

## Infrastructure as code

- * Define infrastructure in code, reviewed and versioned like app code — AWS WAF governance guidance; reviewable, testable, repeatable.
- Prefer immutable, ephemeral units over patching servers in place — Azure WAF reliability ("immutable ephemeral units"); consistency and easy replacement.
- Enforce guardrails as policy in code (preventive, not after-the-fact) — AWS WAF 2026: prevent non-compliant deployments rather than detect them.
- Use flexible, self-service infrastructure (on-demand, elastic, measured) — DORA "flexible infrastructure".
- For larger orgs, offer a paved-road internal platform — DORA "platform engineering"; reduces cognitive load on product teams.

## Config and secrets

- * Store config in the environment, never in code — Twelve-Factor III; the same artifact runs anywhere.
- * Keep secrets out of the repo; use a secrets manager or the CI platform's secret store — leaked secrets in git history are effectively public.
- Give pipelines and services least-privilege, short-lived credentials (e.g. OIDC federation over long-lived keys) — limits damage if the pipeline is compromised (general practice; not from a source fetched this refresh).
- Treat backing services (DB, queue, cache) as attached resources swappable by config — Twelve-Factor IV.

## Observability and operations

- * Emit logs as event streams to stdout; let the platform route them — Twelve-Factor XI.
- Instrument with open standards (OpenTelemetry: traces, metrics, logs, baggage are supported; profiles still in development) — avoids vendor lock-in and correlates signals.
- Watch the four golden signals: latency, traffic, errors, saturation — Google SRE book; covers most user-facing failures.
- Define a few user-centred SLIs/SLOs; never target 100% — SRE book; use the error budget to balance releases against reliability.
- Page on symptoms, not causes; every page must be actionable and urgent — SRE book; avoids alert fatigue.
- Run admin and one-off tasks as one-off processes using the same release — Twelve-Factor XII.
- Hold blameless postmortems and feed fixes back into the backlog — DORA learning culture / generative culture.
- Small projects: platform logs, an uptime check and one error alert are enough to start.

## Measure delivery (DORA)

- Track the five DORA metrics to learn and improve, not as mandated targets or to compete with other teams — DORA lists target-setting as a pitfall (Goodhart's law).
  - Throughput: change lead time (commit to production); deployment frequency; failed deployment recovery time.
  - Instability: change fail rate (deploys needing immediate intervention); deployment rework rate (unplanned deploys caused by production incidents).
- Improve throughput and stability together — DORA: "speed and stability are not tradeoffs"; top performers do well on all five.
- Small projects: just note deploy frequency and how often a deploy needs a fix; skip dashboards.

## AI-assisted delivery (DORA 2025)

- Strengthen the basics before scaling AI coding tools: version control, small batches, code review, loosely coupled architecture, fast feedback — DORA 2025 calls AI an "amplifier" of existing strengths and weaknesses.
- Publish a clear team stance on AI use and give AI tools access to good internal docs/data — both are DORA capabilities (AI Capabilities Model, 2025).
- Keep humans reviewing AI-generated changes and watch instability metrics — AI raised throughput in 2025 data; stability gains depend on the surrounding practices.

## Changed since last refresh

First version of this file (no previous refresh).
Notable recent changes: DORA now uses five metrics (deployment rework rate added in 2024; MTTR became failed deployment recovery time in 2023), and the 2025 report (23 Sep 2025) is the "State of AI-assisted Software Development" with a new AI Capabilities Model. Twelve-Factor was open-sourced by Heroku on 12 Nov 2024; a community revision is in progress but no new version has been released (site still says "Last updated 2017"). SLSA is at v1.2, which adds a Source track.

## Sources

- https://dora.dev/guides/dora-metrics/ (fetched 2026-11-27)
- https://dora.dev/insights/dora-metrics-history/ (fetched 2026-11-27)
- https://dora.dev/capabilities/ (fetched 2026-11-27)
- https://dora.dev/ai/capabilities-model/ (fetched 2026-11-27)
- https://dora.dev/dora-report-2025/ (search result only, fetched 2026-11-27)
- https://cloud.google.com/blog/products/ai-machine-learning/announcing-the-2025-dora-report (secondary, via search summary; fetched 2026-11-27)
- https://www.infoq.com/news/2025/09/dora-state-of-ai-in-dev-2025 (secondary, via search summary; fetched 2026-11-27)
- https://12factor.net/ (fetched 2026-11-27)
- https://12factor.net/blog (fetched 2026-11-27)
- https://www.heroku.com/blog/heroku-open-sources-twelve-factor-app-definition/ (search result only, fetched 2026-11-27)
- https://opengitops.dev/ (fetched 2026-11-27)
- https://slsa.dev/ (fetched 2026-11-27)
- https://slsa.dev/spec/v1.2/build-track-basics (fetched 2026-11-27)
- https://opentelemetry.io/docs/concepts/signals/ (fetched 2026-11-27)
- https://sre.google/sre-book/service-level-objectives/ (fetched 2026-11-27)
- https://sre.google/sre-book/monitoring-distributed-systems/ (fetched 2026-11-27)
- https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html (fetched 2026-11-27)
- https://learn.microsoft.com/en-us/azure/well-architected/reliability/principles (fetched 2026-11-27)
