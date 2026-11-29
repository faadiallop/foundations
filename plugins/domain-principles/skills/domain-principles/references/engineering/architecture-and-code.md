Last refreshed: 2026-11-27

# Software architecture and code design principles

Scale to the project: a small app needs clear modules, tests and good habits, not distributed systems.

## Start simple and let structure emerge

- Start with a well-modularised monolith, not microservices: early speed matters and service boundaries are hard to get right at first (Fowler, Monolith First, 2015).
- Split out a service only when there is a clear reason, peeling off one at a time: refactoring across services is far harder than inside one codebase.
- Do not adopt microservices without rapid provisioning, basic monitoring and rapid automated deployment: Fowler's stated prerequisites (2014).
- Build only what is needed now; avoid code more generic than the problem: Google review guidance flags over-engineering as a defect.
- Base design decisions on real business requirements (recovery targets, service levels, domain model): Azure "Build for the needs of business".

## Structure and dependencies

- Separate concerns into modules with one clear job each: easier to understand, test and change.
- Group things that change for the same reasons; separate things that change for different reasons: Single Responsibility (Robert C. Martin).
- Make modules open for extension but closed for modification: add behaviour without rewriting tested code (Open-Closed).
- Make every implementation of an interface safe to substitute: callers must not be surprised (Liskov).
- Keep interfaces small so users don't depend on what they don't need: smaller blast radius for change (Interface Segregation).
- Depend in the direction of abstraction; high-level policy should not depend on low-level details: (Dependency Inversion).
- Point source dependencies inward: business rules must not import the web framework, UI or database (Clean Architecture's Dependency Rule).
- Keep business rules testable without the UI, database or web server: fast, reliable tests and swappable infrastructure.
- Couple loosely and encapsulate domain knowledge; expose well-defined, versioned APIs between parts: lets parts evolve independently (Azure "Design for evolution").
- Apply DRY where it removes real duplication of knowledge, not where it couples unrelated code: clarity first.

## Designing for production (proportionate)

- Design for failure: detect, retry with limits, time out, and recover automatically: failures are inevitable in distributed systems (Azure "Design for self-healing").
- Keep processes stateless and store state in backing services: lets you scale out and restart freely (Twelve-Factor; Azure "Design to scale out").
- Keep build, release and run as separate stages and keep dev and prod alike: fewer "works on my machine" surprises (Twelve-Factor).
- Keep config out of code; keep secrets in a secret store (see security.md): config varies per deploy, code does not.
- Treat logs as event streams and add metrics and tracing: operations need to see what is happening (Azure "Design for operations").
- Prefer managed services (PaaS) and a managed identity provider over running your own: less to operate (Azure).
- Do a short failure-mode analysis for important paths: plan recovery before the outage (Azure).
- Avoid redundancy, partitioning and async messaging until load or reliability needs demand them: they add real complexity.

## Code quality

- Choose clear, descriptive names, neither cryptic nor unwieldy: code is read far more than written.
- Keep each function and class easy to understand and safe to change: complexity is the main cost of code (Google review guide).
- Write comments that explain why, not what; delete stale ones: the code already says what.
- Follow the project style guide and auto-format; when the guide is silent, match the surrounding code: consistency eases reading.
- Handle errors explicitly at the right level; never swallow them silently: hidden failures become data loss and security holes.
- Refactor continuously in small steps that keep behaviour unchanged: refactoring means changing internal structure to make code easier to understand and cheaper to modify without altering observable behaviour (Fowler).
- Keep refactoring commits separate from feature or bug-fix commits (trivial renames excepted): reviews and rollbacks stay clear (Google small-CL guide).

## Testing

- Shape tests as a pyramid: many fast unit tests, fewer integration tests, very few end-to-end tests: fast feedback, less flakiness (Practical Test Pyramid).
- Push each test as low in the pyramid as it can go; if a high-level test fails with no lower test failing, add the lower test: cheaper diagnosis.
- Remove high-level tests that add no coverage beyond lower ones: duplicated tests cost time and maintenance.
- Test observable behaviour through public interfaces, not internal call sequences: refactoring should not break tests.
- Skip trivial code (plain getters and setters) in unit tests: no value for the cost.
- Cover each boundary (database, file system, external API) with focused integration tests; use test doubles for third parties: realistic yet isolated.
- Use consumer-driven contract tests (e.g. Pact) between separately deployed services: catches breaking API changes before deploy.
- Limit end-to-end and UI tests to core user journeys: they are slow, costly and brittle.
- Treat test code as production code: one condition per test, Arrange-Act-Assert or Given-When-Then, readable over DRY.
- Run fast tests first in the pipeline and slower ones later: quickest possible feedback.
- Ship tests in the same change as the logic they cover; every logic change gets new or updated tests (Google small-CL guide).
- Make sure tests fail when the code is broken: a test that cannot fail proves nothing (Google review guide).

## Changes and code review (Google Engineering Practices)

- Make small, self-contained changes that do one thing; ~100 lines is usually fine, ~1,000 usually too big: faster, more thorough reviews and easier rollback.
- Include a usage of any new API in the same change: reviewers can judge the design.
- Approve a change once it clearly improves overall code health, even if not perfect: continuous improvement beats polish (the "senior principle").
- Never merge a change that makes code health worse, except in an emergency: decay compounds.
- Decide on technical facts and data over personal preference; the style guide is the authority on style: keeps reviews objective.
- Prefix optional polish comments with "Nit:": the author knows what is required.
- Review design, functionality, complexity, tests, naming, comments, style, docs, and every line in context; also say what was done well.
- Update docs (README, reference docs) in the same change as behaviour changes: docs stay true.
- Resolve disagreements by talking, then escalate; never let a change sit unresolved.

## Documenting architecture

- Record each significant decision as an Architecture Decision Record (ADR): context, decision, trade-offs, consequences; ADRs together form the decision log (adr.github.io).
- Write an ADR when a requirement has a measurable effect on architecture or quality (an "architecturally significant requirement"): skip ADRs for routine choices.
- Keep ADRs short and in the repository, next to the code: they stay versioned and findable. Nygard's 2011 format or a one-line Y-statement is enough.
- Draw architecture with the C4 model's levels: system context, containers, components, code: zoom levels suit different readers.
- Draw only the levels that help; for small projects a context and a container diagram usually suffice (practitioner advice, not stated on the C4 home page).
- Keep diagrams notation- and tool-independent, with a key and labelled relationships: anyone can read them.

## Changed since last refresh

First version of this file (no previous refresh).
Notable: these sources are stable; Azure design principles page last revised 2025-09-25 (now grouped as core, operational and strategic principles, adding failure mode analysis); Twelve-Factor site still says "Last updated 2017".

## Sources

- https://martinfowler.com/articles/practical-test-pyramid.html (Ham Vocke, 2018) (fetched 2026-11-27)
- https://martinfowler.com/bliki/MonolithFirst.html (fetched 2026-11-27)
- https://martinfowler.com/bliki/MicroservicePrerequisites.html (fetched 2026-11-27)
- https://martinfowler.com/bliki/DefinitionOfRefactoring.html (fetched 2026-11-27)
- https://google.github.io/eng-practices/review/reviewer/standard.html (fetched 2026-11-27)
- https://google.github.io/eng-practices/review/reviewer/looking-for.html (fetched 2026-11-27)
- https://google.github.io/eng-practices/review/developer/small-cls.html (fetched 2026-11-27)
- https://blog.cleancoder.com/uncle-bob/2020/10/18/Solid-Relevance.html (fetched 2026-11-27)
- https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html (fetched 2026-11-27)
- https://learn.microsoft.com/en-us/azure/architecture/guide/design-principles/ (fetched 2026-11-27)
- https://c4model.com/ (fetched 2026-11-27)
- https://adr.github.io/ (fetched 2026-11-27)
- https://12factor.net/ (fetched 2026-11-27)
- Not from a fetched source: the DRY caveat, explicit error handling, and "context plus container diagrams usually suffice" are general practice; treat as judgement, not citation.
