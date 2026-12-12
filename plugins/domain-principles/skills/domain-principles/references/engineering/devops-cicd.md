Last refreshed: 2026-12-12

Seats: Google; Martin Fowler; GitHub

# CI/CD and DevOps design principles

Scope: how a change travels from a developer's machine to production and is watched there: version control and integration, build and test, deployment and release, infrastructure as code, configuration and secrets, pipeline security, monitoring, and delivery measures. Scale it to the project: a solo or small project needs one mainline, an automated build with fast tests, a one-step deploy with a way back, secrets out of the repository, and an alert on what users feel; dashboards, platforms and formal reviews come with team size and risk. Each point ends with who holds it: two or more seats make a rule; one witness is marked. Google is read through its DORA research and its SRE books; Martin Fowler through his own site; GitHub through its documentation. A fact about one platform is marked with that platform, and its own documents settle it.

## Version control and integration
- Keep everything needed to build, deploy and run in version control: code, tests, schema migrations, test data, configuration, infrastructure definitions, pipeline and monitoring configuration. Reason: what is outside it cannot be reproduced, reviewed or traced. (Google, Martin Fowler)
- Reference each dependency and tool at an exact version, never "the latest". Reason: last year's build must come out the same today. (Google, Martin Fowler, GitHub)
- Merge every developer's work into one shared mainline at least daily, with few and short-lived branches. Reason: long branches hide conflicts until a big, risky merge. (Google, Martin Fowler)
- Build and test every push to the mainline, and run the same checks before pushing. Reason: a fault is found while the change is small and fresh. (Google, Martin Fowler)
- Fix a broken mainline build at once, and revert to the last green build when the fix is not quick. Reason: everyone else builds on the mainline. (Google, Martin Fowler)
- Work in small batches and release often. Reason: a small change fails small and is easy to find and undo, and what is done often gets practised and automated. (Google, Martin Fowler)
- Hide unfinished work behind its interface or a feature flag, and remove each flag once its feature is out. Reason: integration goes on daily without exposing half-built features, and stale flags breed bugs. (Google, Martin Fowler)

## Build and test
- Build with one command, from known versions of every tool and dependency, so that the build is repeatable. Reason: a build that differs by machine cannot be trusted or repeated. (Google, Martin Fowler)
- Build the package once and promote that same package through every environment. Reason: what was tested is what ships. (Google, Martin Fowler)
- Make the build self-testing, with feedback in a few minutes and about ten at most; put slower tests in later pipeline stages. Reason: slow feedback gets skipped, and the commit stage must stay fast. (Google, Martin Fowler)
- Keep many fast unit tests and few broad end-to-end tests, owned and written by the developers. Reason: broad tests are slow, brittle and costly to keep. (Google, Martin Fowler)
- When a later stage or production finds a bug, first write the fastest test that shows it, then fix it. Reason: the bug stays dead, and the gap in the tests is closed. (Google, Martin Fowler)
- Do not let flaky tests stand: move them out of the main suite and fix them quickly. Reason: a suite that fails at random is soon ignored. (Google, Martin Fowler)
- Change the database schema by small versioned migration scripts run by the pipeline, and track which have run. Reason: every version of the code can then be built with the right schema and data. (Google, Martin Fowler)
- Keep test data minimal, made on demand, and masked where it is sensitive; do not copy production whole. Reason: big copies are slow, and they leak private data. (one witness: Google)
- Check for new versions of dependencies automatically, at least daily, and take them through the build. Reason: small updates cost less than a large late one, and security fixes arrive sooner. (Martin Fowler, GitHub)
- Run vulnerability and dependency scanners in the pipeline beside the tests. Reason: a weakness is cheapest to fix where it is found first. (Google, Martin Fowler, GitHub)

## Deployment and release
- Automate deployment to every environment, so that any approved version can go out at the push of a button. Reason: manual steps are where errors creep in and where releases wait. (Google, Martin Fowler, GitHub)
- Use the same deployment process and package for every environment, and test in a close copy of production. Reason: a pass in test then means something in production. (Google, Martin Fowler)
- Keep the deployment scripts simple, and make each step safe to run again. Reason: a deploy that fails halfway must be safe to retry. (one witness: Google)
- Make the pipeline the one route to production, with a record of who changed what and when. Reason: every change is then tested, reviewed and traceable. (Google, Martin Fowler)
- Keep the software always deployable, and make releasing to users a business decision apart from deploying. Reason: release no longer waits on engineering work. (Google, Martin Fowler)
- Roll out by canary, comparing a small share of traffic on the new version with a control on the old, judged by user-facing measures. Reason: a bad release hurts few users and is caught by evidence. (Google, Martin Fowler)
- Make rollback quick and automatic, to the last known good version. Reason: recovery time, not failure count, decides the harm. (Google, Martin Fowler)
- Make schema and interface changes backward-compatible: expand, migrate, then contract. Reason: old and new versions run side by side during rollout, and each step can be undone. (Google, Martin Fowler)
- Run a smoke test after each deploy. Reason: a broken deploy is seen at once. (one witness: Google)
- Guard production with environment protection rules (required reviewers, no self-approval, allowed branches, no admin bypass), and let one deployment run at a time per environment. Reason: production gets the same care as the code, and racing deploys leave it in an unknown state. (platform: GitHub)

## Infrastructure as code
- Define infrastructure in files under version control, and change it only through reviewed changes applied by automation. Reason: environments can be rebuilt, compared and reviewed like code. (Google, Martin Fowler)
- Do not change servers by hand; disable routine shell access and rebuild from the definitions. Reason: hand changes make snowflake servers that no one can reproduce. (one witness: Martin Fowler)
- Replace machines rather than patching them in place, and use fresh, short-lived build runners. Reason: drift has no time to build up, and a compromised machine does not persist. (Martin Fowler, GitHub)
- Give teams self-service infrastructure within guardrails enforced by the platform, not manual gates. Reason: teams move without waiting, and the rules still hold. (one witness: Google)
- Test infrastructure definitions in the pipeline, in small changes. Reason: a broken environment is found before it is used. (one witness: Martin Fowler)
- For larger organisations, offer an internal platform run as a product with a supported easy path, and start with the smallest platform that helps. Reason: it lowers the load on product teams, and an unused platform is waste. (one witness: Google)

## Config and secrets
- Keep environment-specific configuration apart from the built package. Reason: the same package then runs in every environment. (Google, GitHub)
- Never store secrets in the repository or in plain text in workflow files; use the platform's secret store and rotate any that leak. Reason: a secret in history is as good as public. (one witness: GitHub)
- Give each pipeline job the least permission it needs, with the default workflow token read-only, and prefer short-lived cloud credentials through OpenID Connect to long-lived keys. Reason: a compromised job or stolen token then opens little, and not for long. (one witness: GitHub)

## Pipeline and supply-chain security
- Build in a hosted, isolated build, and produce signed provenance for each artifact; verify it before deploying where supply-chain risk matters. Reason: what runs can be traced to its source and build. (Google, GitHub)
- Pass untrusted input such as titles and branch names to scripts through environment variables, not straight into the script. Reason: it closes script injection. (platform: GitHub)
- Lock workflow dependencies with a lockfile, or otherwise pin each action to a full commit SHA, and review third-party actions. Reason: a tag can be moved to malicious code. (platform: GitHub)
- Do not run untrusted pull request code with write tokens or secrets, and keep self-hosted runners off public repositories. Reason: a stranger's code would run with the repository's power. (platform: GitHub)
- Protect workflow and infrastructure files with code owners and required review. Reason: changing the pipeline changes what reaches production. (platform: GitHub)
- Never put secrets in caches, and save caches only from trusted runs. Reason: caches are not signed and can be poisoned. (platform: GitHub)
- Build security into the platform and pipeline: approved libraries, automated security tests and generated audit evidence, rather than a late manual review. Reason: security keeps pace with delivery. (Google, GitHub)

## Observability and operations
- Instrument services with metrics, logs and traces, and keep monitoring configuration in version control. Reason: problems across services can be traced, and monitoring changes are reviewed. (one witness: Google)
- Define a few service level objectives from what users care about, never 100%, spend the error budget on releases, and watch the four golden signals: latency, traffic, errors and saturation. Reason: reliability is balanced against change by an agreed number, and those signals catch most failures users feel. (one witness: Google)
- Alert on symptoms users feel, not on causes; make every page urgent and actionable, and delete alerts that are not. Reason: noise trains people to ignore alerts. (one witness: Google)
- After an incident, write a blameless postmortem that records the actions and causes truly, without shaming persons, and feed the fixes back into the work. Reason: what is hidden recurs; what is confessed and fixed does not. (one witness: Google)
- Share the running of the system between those who build it and those who operate it; do not make one person or a separate team the only ones who know deploys or monitoring. Reason: silos hide operational pain from the people who can remove it. (Google, Martin Fowler)

## Measure delivery (DORA)
- Track the five delivery measures: change lead time, deployment frequency, failed deployment recovery time, change fail rate and deployment rework rate. Reason: together they show both throughput and stability. (one witness: Google)
- Use the measures to learn and improve, per application, and improve speed and stability together; do not set them as targets or compare teams by them. Reason: a measure made a target stops measuring, and the research finds speed and stability are not a trade-off. (one witness: Google)

## AI-assisted delivery (DORA 2025)
- Strengthen version control, small batches, internal data and the internal platform before scaling AI coding tools. Reason: AI amplifies a team's existing strengths and its dysfunctions. (one witness: Google)
- Publish a clear team stance on AI use, and give AI tools access to good internal data under least privilege. Reason: people then know what is allowed, and the tools work from true context. (one witness: Google)
- Keep AI prompts and agent configuration in version control, and keep batches small as AI raises output. Reason: AI adoption often raises instability, and small batches are the countermeasure. (one witness: Google)

## Reducing cost without losing quality
- Replace external change boards with peer review and automated checks. Reason: boards slow delivery and the research finds no stability gain. (Google, GitHub)
- Keep the commit build fast by running quick tests first, in parallel, and slow stages later. Reason: developer waiting time is the largest cost of a slow pipeline. (Google, Martin Fowler)
- Cache dependencies between runs, prefer Linux runners, which cost far less per minute than Windows or macOS, and set a budget and alerts on CI spending in private repositories. Reason: compute minutes are billed, failed runs included, and can run away unseen. (platform: GitHub)
- Prefer a canary on existing capacity to blue-green when cost matters. Reason: blue-green holds twice the resources. (one witness: Google)
- Start with the smallest platform, fewest SLOs and fewest alerts that meet the need. Reason: each extra one costs upkeep and attention. (one witness: Google)

## Rulings
- Martin Fowler prefers pairing or review after integration, with blocking review only when necessary; Google and GitHub hold peer review before merge. Keep review before merge but fast and synchronous, and make it blocking always for workflow, infrastructure and security-sensitive files. Ground: two against one, and the lower cost that still meets the bar.
- Martin Fowler treats feature flags as the last way to hide unfinished work; Google uses flags to separate launch from release. Both stand: prefer hiding behind the interface, and use a flag when release must be decided apart from deploy. Ground: they cover different work, so the earlier steps leave no conflict.
- GitHub says a workflow lockfile supersedes pinning actions by SHA. Use the lockfile where it is adopted, and SHA pins otherwise. Ground: the platform owner settles a fact about its platform.

## Changed since last refresh
- Rebuilt on three seats, pages fetched 2026-12-12 as raw text: Google (DORA and the SRE books), Martin Fowler and GitHub. The seats were chosen by an agent; none is locked.
- Headings kept: Version control and integration; Build and test; Deployment and release; Infrastructure as code; Config and secrets; Observability and operations; Measure delivery (DORA); AI-assisted delivery (DORA 2025). Added: Pipeline and supply-chain security; Reducing cost without losing quality; Rulings. The starred minimum items are gone; the minimum is now in the Scope line.
- Dropped, since no seat holds them on the pages read: logs as a stream to standard output; backing services as attached resources; admin tasks as one-off processes; fast start and graceful shutdown; pull-based GitOps reconciliation by name; the SLSA level names; OpenTelemetry by name. Folded: one codebase per app into one mainline and build once.
- Challenge (GitHub against the Twelve-Factor App, then continuousdelivery.com): both sites were refused by the network, so the challenger could not be read; GitHub stays.

## Sources
- https://dora.dev/capabilities/continuous-integration/ (fetched 2026-12-12)
- https://dora.dev/capabilities/trunk-based-development/ (fetched 2026-12-12)
- https://dora.dev/capabilities/version-control/ (fetched 2026-12-12)
- https://dora.dev/capabilities/working-in-small-batches/ (fetched 2026-12-12)
- https://dora.dev/capabilities/continuous-delivery/ (fetched 2026-12-12)
- https://dora.dev/capabilities/deployment-automation/ (fetched 2026-12-12)
- https://dora.dev/capabilities/database-change-management/ (fetched 2026-12-12)
- https://dora.dev/capabilities/test-automation/ (fetched 2026-12-12)
- https://dora.dev/capabilities/test-data-management/ (fetched 2026-12-12)
- https://dora.dev/capabilities/streamlining-change-approval/ (fetched 2026-12-12)
- https://dora.dev/capabilities/pervasive-security/ (fetched 2026-12-12)
- https://dora.dev/capabilities/flexible-infrastructure/ (fetched 2026-12-12)
- https://dora.dev/capabilities/platform-engineering/ (fetched 2026-12-12)
- https://dora.dev/capabilities/monitoring-and-observability/ (fetched 2026-12-12)
- https://dora.dev/capabilities/generative-organizational-culture/ (fetched 2026-12-12)
- https://dora.dev/capabilities/clear-and-communicated-ai-stance/ (fetched 2026-12-12)
- https://dora.dev/capabilities/ai-accessible-internal-data/ (fetched 2026-12-12)
- https://dora.dev/guides/dora-metrics/ (fetched 2026-12-12)
- https://dora.dev/insights/dora-metrics-history/ (fetched 2026-12-12)
- https://sre.google/sre-book/release-engineering/ (fetched 2026-12-12)
- https://sre.google/sre-book/service-level-objectives/ (fetched 2026-12-12)
- https://sre.google/sre-book/monitoring-distributed-systems/ (fetched 2026-12-12)
- https://sre.google/sre-book/postmortem-culture/ (fetched 2026-12-12)
- https://sre.google/workbook/canarying-releases/ (fetched 2026-12-12)
- https://martinfowler.com/articles/continuousIntegration.html (fetched 2026-12-12)
- https://martinfowler.com/bliki/ContinuousDelivery.html (fetched 2026-12-12)
- https://martinfowler.com/bliki/DeploymentPipeline.html (fetched 2026-12-12)
- https://martinfowler.com/bliki/SelfTestingCode.html (fetched 2026-12-12)
- https://martinfowler.com/bliki/TestPyramid.html (fetched 2026-12-12)
- https://martinfowler.com/articles/nonDeterminism.html (fetched 2026-12-12)
- https://martinfowler.com/bliki/FrequencyReducesDifficulty.html (fetched 2026-12-12)
- https://martinfowler.com/bliki/FeatureFlag.html (fetched 2026-12-12)
- https://martinfowler.com/bliki/CanaryRelease.html (fetched 2026-12-12)
- https://martinfowler.com/bliki/BlueGreenDeployment.html (fetched 2026-12-12)
- https://martinfowler.com/bliki/ParallelChange.html (fetched 2026-12-12)
- https://martinfowler.com/bliki/InfrastructureAsCode.html (fetched 2026-12-12)
- https://martinfowler.com/bliki/SnowflakeServer.html (fetched 2026-12-12)
- https://martinfowler.com/bliki/PhoenixServer.html (fetched 2026-12-12)
- https://martinfowler.com/bliki/ImmutableServer.html (fetched 2026-12-12)
- https://martinfowler.com/bliki/DevOpsCulture.html (fetched 2026-12-12)
- https://docs.github.com/en/actions/reference/security/secure-use (fetched 2026-12-12)
- https://docs.github.com/en/actions/concepts/security/openid-connect (fetched 2026-12-12)
- https://docs.github.com/en/actions/tutorials/authenticate-with-github_token (fetched 2026-12-12)
- https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments (fetched 2026-12-12)
- https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations (fetched 2026-12-12)
- https://docs.github.com/en/actions/get-started/continuous-integration (fetched 2026-12-12)
- https://docs.github.com/en/actions/get-started/continuous-deployment (fetched 2026-12-12)
- https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency (fetched 2026-12-12)
- https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches (fetched 2026-12-12)
- https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching (fetched 2026-12-12)
- https://docs.github.com/en/billing/concepts/product-billing/github-actions (fetched 2026-12-12)
