Last refreshed: 2026-11-30

Seats: AWS; Azure; Google

# Cloud and infrastructure design principles

Scope: the design and running of a workload in the cloud: the shape of the architecture, reliability, security, cost, performance, operations and sustainability. Scale it to the project: a small project needs a budget alert, one region, managed services and a tested restore, not multi-region or formal reviews. Each point ends with who holds it: two or more seats make a rule; one witness is marked. The seats are the Well-Architected Frameworks of Amazon Web Services, Microsoft Azure and Google Cloud. They are vendors, so a fact about a platform's own service comes from that platform's documents, not from this file.

## General design
- Agree what good enough means before designing: users, load, recovery targets, budget. Reason: design from vague aims loops and wastes work. (Azure, Google)
- Add a component only if it serves a business goal, and keep the critical path lean. Reason: every critical component is a point of failure. (one witness: Azure)
- Prefer managed services and platform features to self-built ones. Reason: they cut the work of patching, monitoring and scaling. (Azure, Google)
- Weigh the trade-offs between pillars openly; no design maximises them all. Reason: redundancy, speed and cost pull against each other. (Azure, Google)
- Do not guess capacity: scale in and out with demand. Reason: a wrong guess leaves idle cost or too little capacity. (AWS, Azure, Google)
- Make decisions reversible where possible, and try changes by canary, feature flag or experiment before full commitment. Reason: the design can then change with the business. (one witness: AWS)
- Drive the architecture by data from the running workload, and test at production scale on demand, then remove the test environment. Reason: facts beat assumptions, and the test costs little while it runs. (AWS, Azure)
- Choose each region by the workload's needs: data residency and compliance, latency to users, the services it needs, cost and carbon; not by where the team sits. Reason: the region sets performance, cost and footprint. (AWS, Azure, Google)
- Record decisions in a lightweight, consistent form such as an ADR, and keep diagrams current. Reason: it keeps the context and ends repeated debates. (one witness: AWS)
- Give each team the means to decide well, and check standards by automated mechanisms, not by manual review. Reason: central review does not scale. (one witness: AWS)
- Review the architecture at milestones as a conversation, not an audit. Reason: the aim is to find risk and share knowledge. (one witness: AWS)

## Reliability
- Set reliability outcomes for each critical user flow, not one uptime figure, and do not aim at 100%: be just reliable enough for the user. Reason: 'always up' is untenable and costs without end. (Azure, Google)
- Define service level objectives for what users feel, and use the error budget (the gap to the target) to decide how much risk to take. Reason: it turns reliability into a measure both sides accept. (one witness: Google)
- Name the failure points on critical flows and the blast radius of each. Reason: it shows where resilience pays. (Azure, Google)
- Separate the critical path from components that can run degraded, and design the rest to degrade gracefully under load. Reason: resilience is spent where failure would stop the whole. (Azure, Google)
- Build redundancy in layers and across failure domains (zone first), and avoid a single point of failure. Reason: one fault then cannot stop the service. (Azure, Google)
- Modularise the design to isolate faults, so a failing noncritical component cannot cascade. Reason: a fault stops at its edge. (one witness: Azure)
- Under overload, throttle requests and shed the excess early, at the front end. Reason: some users see errors, but the backend and the whole stay up. (AWS, Google)
- Scale out horizontally and keep applications stateless. Reason: it absorbs spikes, removes the large-machine single point and costs less than scaling up. (Azure, Google)
- Keep documented recovery plans that match the recovery time and point targets, and test them by drill, with data loss and release rollback among the cases. Reason: an untested plan is a hope. (Azure, Google)
- Keep backups immutable and transactionally consistent. Reason: the restored data cannot have been altered or corrupted. (one witness: Azure)
- Automate self-healing and replace instances with ephemeral, identical ones. Reason: it cuts human error and the time to repair. (Azure, Google)
- Make the system observable: correlate telemetry across components and user flows, and alert on prioritised, actionable conditions. Reason: you must know that, when and why it failed. (Azure, Google)
- Simulate failures before production and, when mature, in it; hold game days. Reason: recovery expectations are then real. (AWS, Azure, Google)
- Learn from every incident by a blameless postmortem. Reason: blame hides the cause. (Azure, Google)
- Overprovision critical redundant components so a failure is absorbed before scaling starts. Reason: the system keeps full capacity during the fault. (one witness: Azure)

## Security
- Build security in from the design phase, not at the end. Reason: a later fix costs more and leaves gaps. (AWS, Azure, Google)
- Verify explicitly, grant least privilege for the right duration, and assume breach. Reason: a failed control then does not mean a lost workload. (Azure, Google)
- Give people, services and pipelines only the access they need, under conditions. Reason: it limits what a stolen identity can do. (AWS, Azure)
- Classify data by sensitivity, and encrypt it at rest and in transit by that level. Reason: stolen data is unreadable. (AWS, Azure)
- Rely on the provider's default encryption at rest, and choose customer-managed keys where rules or the separation of duties require control of generation, storage and rotation. Reason: the default covers most data, and own keys add control where it is owed. (one witness: Google)
- Layer defences and segment by trust boundary, host, network and application. Reason: one weakness does not open the whole. (AWS, Azure)
- Keep an incident response plan, with roles and detection, and rehearse it. Reason: in a crisis a written plan prevents confusion. (AWS, Azure)
- Know the compliance duties that bind the workload before choosing controls. Reason: it prevents penalties and wrong assurance. (Azure, Google)
- Move security checks early in the lifecycle: prevent defects before a change, and find and fix them fast after it. Reason: early is cheaper and quicker. (one witness: Google)
- Prevent non-compliant deployments by guardrails (service control policies, permission boundaries, config rules), not only detect them later. Reason: prevention costs less than cleanup. (one witness: AWS)
- Verify the origin of software and its updates, sign and attest builds, and scan the supply chain. Reason: attackers inject faults upstream. (one witness: Azure)
- Keep an asset inventory, threat-model, and test by external ethical hackers on a schedule. Reason: it finds attack paths first. (one witness: Azure)
- Give recovery resources the same security as production. Reason: a failover to an insecure copy restores the breach. (one witness: Azure)
- Keep an audit trail of access. Reason: it speeds detection and recovery. (one witness: Azure)

## Cost
- Estimate a cost model with total cost of ownership, not price alone, and judge spend by business value. Reason: cost that serves no goal is waste. (Azure, Google)
- Set budgets with alerts from the start, and bound spend by guardrails and quotas. Reason: it stops unapproved or runaway charges. (Azure, Google)
- Make each team accountable for what it builds, with its own budget and cost view. Reason: choices are made by those who see their cost. (Azure, Google)
- Label resources by owner, product and environment, and enforce the labels by automation. Reason: cost that cannot be attributed cannot be managed. (one witness: Google)
- Right-size, autoscale, and shut down what is idle. Reason: you pay for use. (AWS, Azure, Google)
- Treat environments differently: not every one needs production's size, features or logging. Reason: it saves cost where the risk is low. (one witness: Azure)
- Use commitment discounts for resources you will keep. Reason: the same resource costs less. (Azure, Google)
- Count the cost of managing a resource, not only its price. Reason: managed services often cost less overall. (Azure, Google)
- Remove cost that no longer earns its place. Reason: spend should follow value. (one witness: AWS)

## Performance efficiency
- Define performance requirements for each layer before design. Reason: you cannot measure what you have not defined. (Azure, Google)
- Choose resources to fit the workload and revisit them as demand changes; there is no one-size-fits-all. Reason: fit gives speed without waste. (Azure, Google)
- Plan capacity from a model and the service limits and quotas, and scale down as load falls. Reason: it avoids both shortage and idle cost. (Azure, Google)
- Load-test early and in the pipeline, and test with real load in production. Reason: it keeps the system from sliding back from its targets. (Azure, Google)
- Use caching to avoid needless round trips to the data layer, and a CDN or caching service for content, where measurement shows they help. Reason: lower latency and less load for the same work. (AWS, Azure, Google)
- Monitor against the targets as a continuing cycle of requirement, design, monitor and optimise. Reason: performance is not a one-time act. (Azure, Google)

## Operational excellence
- Define infrastructure as code, keep it in source control with pipeline definitions, and deploy through a pipeline. Reason: it is repeatable, reviewable and testable. (AWS, Azure)
- Deploy by small changes, progressive rollout and fast rollback. Reason: a bad change reaches few users and is undone quickly. (AWS, Google)
- Automate routine operations and change management. Reason: it removes human error. (Azure, Google)
- Use metrics, logs and traces each for its own purpose; act on metrics. Reason: acting on logs needs parsing. (Azure, Google)
- Collect just enough telemetry and keep it just long enough, and run monitoring apart from the workload's own stack. Reason: it limits cost and noise, and each can change alone. (one witness: Azure)
- Write the standards for code, deployment and processes, document them and enforce them by automated checks. Reason: it gives consistency and fewer errors. (one witness: Azure)
- Set up the organisation's foundations once (identity, billing, logging, guardrails) so each workload inherits them. Reason: workloads then start consistent. (one witness: AWS)

## Sustainability
- Right-size, archive old data and remove idle resources. Reason: less use means less energy and lower cost. (AWS, Google)
- Do not treat sustainability as a trade against the other pillars: an efficient workload is also faster and cheaper. Reason: the aims line up. (one witness: Google)

## Reducing cost without losing quality
- Choose the simplest design that meets the requirement: managed services, one region, no speculative component. Reason: build, run and risk fall and the target is still met. (Azure, Google)
- Match redundancy and testing effort to each flow's criticality. Reason: resilience spent on a deferrable part buys nothing. (Azure, Google)
- Right-size and scale to demand, and delete idle resources and unused environments. Reason: the bill follows use. (AWS, Azure, Google)

## Rulings
- Azure advises overprovisioning for redundant critical components; Azure and Google advise right-sizing. Overprovision only the critical path, and only to the target. Ground: two against one, and the lower cost that still meets the bar.
- Google says replicate critical components across zones and regions; Azure says add redundancy as the requirement justifies. Use zones by default and add a region only when the target demands it. Ground: the lower cost that still meets the bar.
- AWS says spread architecture to the teams; Azure says use a central operations team. Both stand: the centre supplies foundations and guardrails, the team owns its workload. Ground: they cover different work, so the earlier steps leave no conflict.

## Changed since last refresh
- Rebuilt on three seats, pages fetched 2026-11-30 as raw text. The seats were chosen by an agent; none is locked.
- Headings kept: General design; Reliability; Security; Cost (the heading "Cost (FinOps)" is now "Cost", since the FinOps Foundation is not a seat); Performance efficiency; Operational excellence; Sustainability. Added: Reducing cost without losing quality; Rulings.
- Challenge (AWS against the Cloud Native Computing Foundation, read through its cloud native definition and Kubernetes concepts pages), three judges: Scripture, AWS (judged again with the King James text fetched: it counts the cost and keeps the work in proportion, which CNCF's definition does not; CNCF is plainer); Fruit, CNCF by a slight margin (its published case studies give numbers, AWS's give none; all self-reported); Reasons, AWS (it gives each principle a ground and names its trade-offs). Two of three: AWS stays. The one idea worth borrowing, declaring the desired state and letting a loop reconcile it, rests on one Kubernetes page and is not added.
- Corrected before merge, from the seats' pages read in full: caching and CDNs, and region choice, are restored, since the seats hold them; fault isolation keeps only Azure's modular design, and the overload point is Google's throttling and early shedding with AWS's; the error budget rests on Google alone; key management is restored as Google's one witness.
- Why each seat sits: AWS, on its reasons (each design principle names its ground) after the challenge. Azure, on its reasons (each principle names a benefit and a cost), not yet challenged. Google, on its reasons (each rule names the harm it prevents), not yet challenged.
- Dropped, with reason: the FinOps Foundation points (central rate optimisation, collaboration; finops.org is not a seat, and Azure and Google hold the kept cost points); the SRE book as a source (Google's own pillar pages hold SLOs and error budgets, kept above); keeping secrets in a managed store and free tiers (Azure's security and cost principles and Google's security and cost pages, read in full, do not hold them; AWS's best-practice pages on them returned 404, so only its security overview was read); 'stateless services decoupled by design' as a separate point (merged with scaling out); the starred-minimum marks (the scope line now says the small-project minimum).
- Not reached: Azure's reliability principles were read in full, and its security, cost, operations and performance principles as extracted text. AWS pillar pages are overviews, and the best-practice pages under them were not read, so AWS holds few points beyond the framework and design principles pages. Google's one-page pillar pages are long and were searched for principles, not read line by line.

## Sources
- https://docs.aws.amazon.com/wellarchitected/latest/framework/framework.md (fetched 2026-11-30)
- https://docs.aws.amazon.com/wellarchitected/latest/framework/design-principles.html (fetched 2026-11-30)
- https://docs.aws.amazon.com/wellarchitected/latest/framework/workloads.html (fetched 2026-11-30)
- https://docs.aws.amazon.com/wellarchitected/latest/framework/security.html (fetched 2026-11-30)
- https://docs.aws.amazon.com/wellarchitected/latest/framework/perf-design-principles.html (fetched 2026-11-30)
- https://docs.aws.amazon.com/wellarchitected/latest/performance-efficiency-pillar/welcome.html (fetched 2026-11-30)
- https://docs.aws.amazon.com/wellarchitected/latest/sustainability-pillar/sus_sus_region_a2.html (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/well-architected/pillars (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/well-architected/reliability/principles (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/well-architected/security/principles (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/well-architected/cost-optimization/principles (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/well-architected/operational-excellence/principles (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/well-architected/performance-efficiency/principles (fetched 2026-11-30)
- https://docs.cloud.google.com/architecture/framework (fetched 2026-11-30)
- https://docs.cloud.google.com/architecture/framework/reliability/printable (fetched 2026-11-30)
- https://docs.cloud.google.com/architecture/framework/security/printable (fetched 2026-11-30)
- https://docs.cloud.google.com/architecture/framework/cost-optimization/printable (fetched 2026-11-30)
- https://docs.cloud.google.com/architecture/framework/operational-excellence/printable (fetched 2026-11-30)
- https://docs.cloud.google.com/architecture/framework/performance-optimization/printable (fetched 2026-11-30)
- https://docs.cloud.google.com/architecture/framework/sustainability (fetched 2026-11-30)
- https://docs.cloud.google.com/architecture/framework/sustainability/printable (fetched 2026-11-30)
