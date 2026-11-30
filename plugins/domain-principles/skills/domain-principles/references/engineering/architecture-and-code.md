Last refreshed: 2026-11-30

Seats: Fowler; Google; Azure

# Software architecture and code design principles

Scope: the structure of a system, the code in it, its tests, and the way changes are reviewed and recorded. Scale it to the project: a small app needs clear modules, tests and good habits, not distributed systems. Each point ends with who holds it: two or more seats make a rule; one witness is marked. The seats are Martin Fowler (martinfowler.com), Google (its Engineering Practices and Testing Blog) and the Microsoft Azure Architecture Center; Azure's design principles are guidance, so its points are marked as witnesses, not as platform facts.


## Start simple and let structure emerge
- Build a new application as a modular monolith first. Reason: early on, speed and feedback matter most, and even experienced architects get service boundaries wrong at the start. (one witness: Fowler)
- Do not consider microservices unless the system is too complex to manage as one application. Reason: they add a premium of deployment, monitoring, failure and consistency work. (one witness: Fowler)
- Without rapid provisioning, basic monitoring and rapid deployment, do not use microservices. Reason: these are the baseline for running many small services. (one witness: Fowler)
- Split a part out only for a reason of its own, such as a different scaling need, and peel it off at the edge, one at a time. Reason: refactoring across services is far harder than inside one. (Fowler, Azure)
- Pay attention to modularity from the start, at API boundaries and in how data is stored. Reason: a system with tangled dependencies cannot be sensibly broken apart later. (Fowler, Azure)
- Solve the problem that is known now, not one that may arrive; build no capability for a feature you are not yet shipping. Reason: the future problem is better solved when its real shape is seen. (Fowler, Google)
- Treat an abstraction that makes the code for today's requirements harder to understand as guilty until shown useful. Reason: unused flexibility costs to build, delays other work and costs to carry. (one witness: Fowler)
- Do not use Yagni to excuse neglecting the code: it needs code that is easy to change, kept so by refactoring, self-testing code and continuous delivery. Reason: without them Yagni turns into a curse. (one witness: Fowler)
- Base each design decision on a business requirement: recovery time and point objectives, service levels, the domain model, growth and cost. Reason: redundancy beyond the requirement adds cost for no benefit. (one witness: Azure)


## Structure and dependencies
- Couple loosely and keep related functions together, so one service changes without changing another. Reason: tight coupling makes a change in one part break another. (one witness: Azure)
- Encapsulate domain knowledge in the part that owns it, and keep it out of gateways and clients. Reason: otherwise every client must enforce the rules. (one witness: Azure)
- Keep domain logic apart from infrastructure such as messaging and persistence, so business rules run in tests without them. Reason: each can change without the other, and tests stay fast. (Azure, Fowler)
- Expose a well-defined, versioned API between parts and test against its contract. Reason: a part can change without coordinating with every caller. (Azure, Fowler)
- Use fitness functions to guard the qualities the architecture needs as it changes. Reason: they give an objective check on its integrity. (one witness: Azure)
- Deploy each part independently where parts are separate. Reason: bug fixes and features then reach users faster and more safely. (one witness: Azure)


## Designing for production (proportionate)
- Design for failure: detect it, retry transient errors, protect a failing service with a circuit breaker, isolate resources with bulkheads, expose health endpoints, and degrade gracefully. Reason: failures are certain in a distributed system. (one witness: Azure)
- Test the failure paths with fault injection. Reason: a failure path can lie untried in production for a long time. (one witness: Azure)
- Fit redundancy and self-healing to the cost, targets and downtime the business accepts, and prove that a redundant part really improves availability. Reason: they add complexity. (one witness: Azure)
- Avoid session stickiness and find the bottleneck before adding instances. Reason: a stateful part is the likeliest bottleneck, and more web servers do not help a slow database. (one witness: Azure)
- Minimise coordination: communicate asynchronously, accept eventual consistency, make operations idempotent and use optimistic concurrency. Reason: coordination limits scale. (one witness: Azure)
- Make every part observable: logs with one schema, a correlation ID across services, tracing and metrics. Reason: operations need to see what is happening. (Azure, Fowler)
- Automate provisioning, deployment and monitoring, and keep configuration in version control. Reason: a repeatable task is less prone to human error. (Azure, Fowler)
- Use managed services and an identity service in place of running your own. Reason: less to operate, and credential storage is a liability. (one witness: Azure)
- Analyse failure modes of the important paths during design, rating each by risk and impact. Reason: plan recovery before the outage. (one witness: Azure)


## Code quality
- Keep each line, function and class easy to understand and safe to change. Reason: too complex means readers cannot grasp it quickly or callers are likely to introduce bugs. (Google, Fowler)
- Follow Beck's four rules in priority order: passes the tests, reveals intention, no duplication, fewest elements. Reason: simple design is what makes later change cheap. (one witness: Fowler)
- Pick names long enough to say what the thing is or does and short enough to read. Reason: the name is the first documentation. (one witness: Google)
- Write comments that explain why; make unclear code simpler instead of explaining what it does. Delete comments the change makes stale. Reason: only a comment can hold reasoning the code cannot. (one witness: Google)
- Follow the style guide, which is the authority on style; where it is silent, match the surrounding code. Reason: consistency eases reading. (one witness: Google)
- Treat a code smell as a prompt to look deeper, not as a verdict. Reason: smells point to deeper problems but are not always one. (one witness: Fowler)
- Refactor in small steps that keep observable behaviour the same. Reason: it makes code easier to understand and cheaper to modify. (one witness: Fowler)
- Keep a refactoring in its own change, apart from a feature or fix; a small rename may ride along. Reason: each is easier to review and to roll back. (one witness: Google)
- Do not trade design for speed: neglected quality slows later work, and good design lets a team go faster for longer. Reason: shortcuts under pressure are how codebases decay. (Fowler, Google)
- Clean up the complexity a change adds before it merges; pay down old cruft a little with each feature. Reason: a clean-up promised for later rarely comes, and cruft costs interest on every feature. (Google, Fowler)


## Testing
- Shape tests as a pyramid: many small fast tests, some larger ones, very few end to end. Reason: end-to-end tests are slow, brittle and hard to trace to a cause. (Fowler, Google)
- Push each test as far down as it can go; if a high-level test fails and no lower one does, add the lower one first. Reason: a lower test finds the cause faster and guards against return. (one witness: Fowler)
- Delete a high-level test that adds no confidence beyond the lower ones. Reason: every test costs to write, read, run and change. (one witness: Fowler)
- Limit end-to-end and UI tests to the few journeys that carry the core value. Reason: they cost most to keep. (one witness: Fowler)
- Test observable behaviour through public interfaces, not internal call sequences. Reason: a refactoring should not break tests. (one witness: Fowler)
- Skip trivial code such as plain getters and setters. Reason: a test of it adds cost and no confidence. (one witness: Fowler)
- Test each boundary (database, files, external API) with a focused integration test and stub third parties. Reason: realistic and still isolated. (one witness: Fowler)
- Use consumer-driven contract tests between separately deployed services. Reason: a breaking change shows before deploy. (Fowler, Azure)
- Treat test code as production code: one condition per test, arrange-act-assert, readable before DRY, and wait for the third repeat before extracting. Reason: tests must be maintained too. (Fowler, Google)
- Run fast tests first in the pipeline and slow ones later; fix a broken build at once and keep the build fast. Reason: feedback soon after the change. (one witness: Fowler)
- Write comprehensive automated tests with the code, runnable with one command and run often. Reason: assume non-trivial code without tests is broken. (Fowler, Google)
- Make sure a test fails when the code is broken and gives no false alarm when the code changes. Reason: a test that cannot fail proves nothing, and a coverage number does not show it. (Google, Fowler)
- Use coverage to find untested parts, not as a target; judge enough testing by few escaped bugs and by fearless change. Reason: a target is met by weak tests. (one witness: Fowler)
- Add tests before refactoring code that has none. Reason: they show the behaviour is unchanged. (Google, Fowler)


## Changes and code review (Google Engineering Practices)
- Approve a change once it clearly improves the overall health of the code, even if not perfect; seek continuous improvement, not perfection. Reason: nothing improves if nothing is submitted. (one witness: Google)
- Never merge a change that worsens code health, except in an emergency. Reason: codebases decay by small decreases. (one witness: Google)
- Make each change one self-contained thing; about 100 lines is usually right and 1,000 too large, and the number of files counts too. Reason: quicker, fuller review, fewer bugs and easy rollback. (one witness: Google)
- Integrate to the mainline every day. Reason: small, frequent integrations hurt less than large rare ones. (one witness: Fowler)
- Put a use of any new API in the same change. Reason: reviewers can judge the design. (one witness: Google)
- Decide on technical facts and data, not preference; where several approaches are valid, accept the author's. Reason: design rests on principles. (one witness: Google)
- Review design first, then function, complexity, tests, naming, comments, style and docs, looking at every line in its context, and say what was done well. Reason: reading only the changed lines misses its place in the whole. (one witness: Google)
- Update the docs in the same change as the behaviour. Reason: docs stay true. (one witness: Google)
- Write the description as what changed and why, with an imperative first line that stands alone. Reason: it is a record that readers will search for years on. (one witness: Google)


## Documenting architecture
- Record each significant decision as an architecture decision record: the context, the decision, its consequences and trade-offs, and its status. Reason: the record lets people years on see why the system is as it is, and writing it clarifies thought. (Fowler, Azure)
- Record only decisions that shape the structure or key qualities, or are hard to reverse. Reason: routine choices would bury the log. (one witness: Azure)
- Keep each record short, one file per decision, in the code's repository (for example doc/adr), in plain markup. Reason: it stays versioned and findable. (one witness: Fowler)
- Never edit an accepted record: supersede it with a new one and link them. Reason: the log shows how long each decision governed. (one witness: Fowler)
- Draw diagrams in layers, a context diagram leading to a container diagram, each with a title, date, author and consistent notation, kept in version control. Reason: a single overloaded diagram hides more than it shows. (one witness: Azure)


## Reducing cost without losing quality
- Choose the simplest design that meets the requirement: a modular monolith, managed services, no speculative feature. Reason: the cost of build, delay and carry falls and quality is unchanged. (Fowler, Azure)
- Review for design and complexity first, and leave polish optional. Reason: nits cost author time and do not change health. (one witness: Google)
- Remove duplicated tests and keep tests low in the pyramid. Reason: the suite runs faster at the same confidence. (one witness: Fowler)


## Rulings
- Azure's principles suit large systems (redundancy, partitioning, asynchronous messaging); Fowler and Google say build only what is needed now. Add them only when load or a business target demands. Ground: two against one on need, and the lower cost that still meets the bar.
- Azure's design for evolution leans toward microservices; Fowler says a monolith first. Take the monolith first for a new system. Ground: two against one, since Azure's own pages also tell the reader to match cost to need, and the course easier to undo.
- Fowler says pay old debt gradually; Google says clean new complexity before merge. Both stand, one for old code, one for the change. Ground: they cover different code, so the earlier steps leave no conflict.


## Changed since last refresh
- Rebuilt on three seats, pages fetched 2026-11-30 as raw text. The seats were chosen by an agent; none is locked.
- Headings kept: Start simple and let structure emerge; Structure and dependencies; Designing for production (proportionate); Code quality; Testing; Changes and code review (Google Engineering Practices); Documenting architecture. Added: Reducing cost without losing quality; Rulings.
- Challenge (Fowler against Robert C. Martin), three judges: Scripture, the sitting seat (Fowler counts the cost, Luke 14:28-30 with Prov. 24:27, and keeps proportion, Matt. 23:23; Martin keeps order and foundation, 1 Cor. 14:40 with Isa. 28:16-17, but showed no cost-counting); Fruit, a tie with a slight edge to Fowler (one measured input and one self-reported case; only proxy studies of SOLID); Reasons, the sitting seat (he states costs and objections). Fowler stays.
- Why each seat sits: Fowler, on his reasons (each practice names its cost and objection). Google, on its reasons (each rule names the harm it prevents), not yet challenged. Azure, on its reasons (each principle gives a mechanism), not yet challenged.
- Dropped, with reason: SOLID by name, the Dependency Rule and Clean Architecture (Robert C. Martin is not a seat; Azure and Fowler hold the testable-core point, kept above); the Twelve-Factor points on stateless processes, build-release-run stages, dev and prod alike, config out of code and logs as streams (not a seat; Azure holds config as code and observability, kept above); the DRY caveat as a general rule (Fowler holds it for tests only); explicit error handling (no seat page read holds it); the C4 model by name (Azure holds the layered diagrams, kept above); the Y-statement form of an ADR (not on the pages read); Azure's SLA examples; for length, seven one-witness points: partitioning around limits, one shared schema, local failures first, a discardable first version (Fowler), review response time, resolving review disagreements, and the 'Nit:' prefix.
- Not reached: the Azure failure-mode page returned 404, so that point rests on the design principles page; Azure pages were read as raw text but only their recommendations, not every linked pattern page. Google's language style guides were not read.

## Sources
- https://martinfowler.com/bliki/MonolithFirst.html (fetched 2026-11-30)
- https://martinfowler.com/bliki/MicroservicePrerequisites.html (fetched 2026-11-30)
- https://martinfowler.com/bliki/MicroservicePremium.html (fetched 2026-11-30)
- https://martinfowler.com/bliki/Yagni.html (fetched 2026-11-30)
- https://martinfowler.com/bliki/SacrificialArchitecture.html (fetched 2026-11-30)
- https://martinfowler.com/bliki/DefinitionOfRefactoring.html (fetched 2026-11-30)
- https://martinfowler.com/bliki/TechnicalDebt.html (fetched 2026-11-30)
- https://martinfowler.com/bliki/DesignStaminaHypothesis.html (fetched 2026-11-30)
- https://martinfowler.com/bliki/CodeSmell.html (fetched 2026-11-30)
- https://martinfowler.com/bliki/BeckDesignRules.html (fetched 2026-11-30)
- https://martinfowler.com/bliki/TestPyramid.html (fetched 2026-11-30)
- https://martinfowler.com/bliki/TestCoverage.html (fetched 2026-11-30)
- https://martinfowler.com/bliki/SelfTestingCode.html (fetched 2026-11-30)
- https://martinfowler.com/articles/practical-test-pyramid.html (fetched 2026-11-30)
- https://martinfowler.com/articles/continuousIntegration.html (fetched 2026-11-30)
- https://martinfowler.com/bliki/ArchitectureDecisionRecord.html (fetched 2026-11-30)
- https://google.github.io/eng-practices/review/reviewer/standard.html (fetched 2026-11-30)
- https://google.github.io/eng-practices/review/reviewer/looking-for.html (fetched 2026-11-30)
- https://google.github.io/eng-practices/review/reviewer/speed.html (fetched 2026-11-30)
- https://google.github.io/eng-practices/review/reviewer/pushback.html (fetched 2026-11-30)
- https://google.github.io/eng-practices/review/developer/small-cls.html (fetched 2026-11-30)
- https://google.github.io/eng-practices/review/developer/cl-descriptions.html (fetched 2026-11-30)
- https://testing.googleblog.com/2015/04/just-say-no-to-more-end-to-end-tests.html (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/architecture/guide/design-principles/ (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/architecture/guide/design-principles/self-healing (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/architecture/guide/design-principles/scale-out (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/architecture/guide/design-principles/design-for-operations (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/architecture/guide/design-principles/design-for-evolution (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/architecture/guide/design-principles/build-for-business (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/architecture/guide/design-principles/minimize-coordination (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/architecture/guide/design-principles/partition (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/architecture/guide/design-principles/redundancy (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/architecture/guide/design-principles/managed-services (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/architecture/guide/design-principles/identity (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/well-architected/architect-role/architecture-decision-record (fetched 2026-11-30)
- https://learn.microsoft.com/en-us/azure/well-architected/architect-role/design-diagrams (fetched 2026-11-30)
