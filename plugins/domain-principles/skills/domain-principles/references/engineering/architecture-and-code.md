Last refreshed: 2026-12-10

Seats: Fowler; Google; Lauren Tan
Locked: Lauren Tan

# Software architecture and code design principles

Scope: the structure of a system, the code in it, its tests, and the way changes are reviewed and recorded. Scale it to the project: a small app needs clear modules, tests and good habits, not distributed systems. Each point ends with who holds it: two or more seats make a rule; one witness is marked. The seats are Martin Fowler (martinfowler.com), Google (its Engineering Practices and Testing Blog) and Lauren Tan (the principle skills of her pstack, read as code in its public repository). Design for large distributed systems is in `cloud-infrastructure.md`.


## Start simple and let structure emerge
- Build a new application as a modular monolith first. Reason: early on, speed and feedback matter most, and even experienced architects get service boundaries wrong at the start. (one witness: Fowler)
- Do not consider microservices unless the system is too complex to manage as one application. Reason: they add a premium of deployment, monitoring, failure and consistency work. (one witness: Fowler)
- Without rapid provisioning, basic monitoring and rapid deployment, do not use microservices. Reason: these are the baseline for running many small services. (one witness: Fowler)
- Split a part out only for a reason of its own, such as a different scaling need, and peel it off at the edge, one at a time. Reason: refactoring across services is far harder than inside one. (one witness: Fowler)
- Pay attention to modularity from the start, at API boundaries and in how data is stored. Reason: a system with tangled dependencies cannot be sensibly broken apart later. (one witness: Fowler)
- Solve the problem that is known now, not one that may arrive: design for observed use, and build no capability, validator or guard for a case not yet met. Reason: the future problem is better solved when its real shape is seen. (Fowler, Google, Lauren Tan)
- Justify every option and flag you add, and choose a good default where one serves. Reason: each option is a decision handed to the user and a path to test and carry, and a good default spares most users the choice. (one witness: Lauren Tan)
- Treat an abstraction that makes the code for today's requirements harder to understand as guilty until shown useful, and distrust one that adds indirection without removing branches or invalid states. Reason: unused flexibility costs to build, delays other work and costs to carry. (Fowler, Lauren Tan)
- Do not use Yagni to excuse neglecting the code: it needs code that is easy to change, kept so by refactoring, self-testing code and continuous delivery. Reason: without them Yagni turns into a curse. (one witness: Fowler)
- Remove complexity before adding: delete dead code, redundant checks and stubs first, then build. Reason: the new work then stands on a simpler base. (one witness: Lauren Tan)
- Get the shape of the data right before writing logic: define the core types early and choose structures that match the main access paths. Reason: downstream code then becomes obvious. (one witness: Lauren Tan)
- Fit a new requirement by redesigning as if it had been assumed from the start, then deliver that redesign in steps. Reason: bolting it on spends the design's room to change. (one witness: Lauren Tan)


## Structure and dependencies
- Keep domain logic in plain functions apart from frameworks, messaging and persistence, called by a thin shell, so business rules run in tests without them. Reason: each can change without the other, and tests stay fast. (Fowler, Lauren Tan)
- Expose a well-defined, versioned API between parts and test against its contract. Reason: a part can change without coordinating with every caller. (one witness: Fowler)
- Validate, narrow types and handle errors where data crosses a system boundary (command line, config, network, external API), parsing raw data into domain types there; inside, trust the types. Reason: a check on data that crossed no boundary is redundant. (one witness: Lauren Tan)
- Encode the domain in a data structure (a state machine, a typed model, a tagged union) in place of conditionals scattered across files; keep plain code where the shape is clear, local and unlikely to grow. Reason: the right structure makes invalid states unrepresentable and deletes branches. (one witness: Lauren Tan)
- Give two values that share a primitive type but mean different things a type each, and derive a type from the schema that owns its shape. Reason: the compiler then rejects mismatched values and unhandled cases. (one witness: Lauren Tan)
- Put each decision behind one source of truth, and state an invariant once at the boundary, not in every consumer. Reason: the choice is then made, and changed, in one place. (one witness: Lauren Tan)
- When a new internal interface replaces an old one that no outside user depends on, move the callers and delete the old one in the same wave. Reason: compatibility code kept for a move becomes lasting debt. (one witness: Lauren Tan)


## Designing for production (proportionate)
- Make every part observable: logs with one schema, a correlation ID across services, tracing and metrics. Reason: operations need to see what is happening. (one witness: Fowler)
- Automate provisioning, deployment and monitoring, and keep configuration in version control. Reason: a repeatable task is less prone to human error. (one witness: Fowler)
- Make every state-changing operation reach the same end state however often it runs and wherever the last run stopped: read the present state, compare it with the goal and apply only the difference. Reason: commands run amid crashes, restarts and retries. (one witness: Lauren Tan)
- Where concurrent actors might write the same file, key or object, give each its own and merge where the state is read; serialise access by structure (a lock file, a single writer) only when one shared target is a real invariant. Reason: an instruction is not concurrency control. (one witness: Lauren Tan)
- Before trusting a measured number, name what limits it from a profile or counters taken during a run, and rule out what else it could be measuring. Reason: a number can measure errors, cached work, code that never ran or noise. (one witness: Lauren Tan)


## Code quality
- Keep each line, function and class easy to understand and safe to change. Reason: too complex means readers cannot grasp it quickly or callers are likely to introduce bugs. (Google, Fowler)
- Follow Beck's four rules in priority order: passes the tests, reveals intention, no duplication, fewest elements. Reason: simple design is what makes later change cheap. (one witness: Fowler)
- Pick names long enough to say what the thing is or does and short enough to read. Reason: the name is the first documentation. (one witness: Google)
- Delete every comment except five kinds: a licence header; behaviour forced by a dependency, platform, vendor or protocol we cannot change; a lint suppression whose rule is faulty, pedantic or style-only, or a formatter ignore; a doc comment defining a public API; an issue or RFC link for a constraint code cannot express. Delete a comment that explains a surprise in our own code and reshape the code (rename, extract, retype) until it needs none; turn a "do not remove" comment into a type, test or lint, then delete it. Reason: a comment drifts from the code, and the need for one marks code that should be clearer or a rule that a check should hold. (one witness: Lauren Tan)
- Follow the style guide, which is the authority on style; where it is silent, match the surrounding code. Reason: consistency eases reading. (one witness: Google)
- Treat a code smell as a prompt to look deeper, not as a verdict. Reason: smells point to deeper problems but are not always one. (one witness: Fowler)
- Refactor in small steps that keep observable behaviour the same. Reason: it makes code easier to understand and cheaper to modify. (one witness: Fowler)
- Keep a refactoring in its own change, apart from a feature or fix; a small rename may ride along. Reason: each is easier to review and to roll back. (one witness: Google)
- Do not trade design for speed: neglected quality slows later work, and good design lets a team go faster for longer. Reason: shortcuts under pressure are how codebases decay. (Fowler, Google)
- Clean up the complexity a change adds before it merges; pay down old cruft a little with each feature. Reason: a clean-up promised for later rarely comes, and cruft costs interest on every feature. (Google, Fowler)
- Collapse layers that only forward (a wrapper with one caller, an adapter with one implementation) and narrow the scope of mutable state. Reason: a reader must trace every layer and hold every hidden state in mind. (one witness: Lauren Tan)
- Make the smallest change that solves the problem. Reason: fewer lines beat elegant boilerplate. (one witness: Lauren Tan)
- Fix a bug at the first place the system went wrong, not where it surfaced: reproduce it first, add a guard only where the state it handles is legitimate, and fix every place with the same fault. Reason: a guard on a state that should never exist hides the bug. (one witness: Lauren Tan)
- When two fixes that share one premise have failed the same check, write the premise down and test it before writing a third. Reason: the fault may lie in the premise, not in the fixes. (one witness: Lauren Tan)


## Testing
- Shape tests as a pyramid: many small fast tests, some larger ones, very few end to end. Reason: end-to-end tests are slow, brittle and hard to trace to a cause. (Fowler, Google)
- Push each test as far down as it can go; if a high-level test fails and no lower one does, add the lower one first. Reason: a lower test finds the cause faster and guards against return. (one witness: Fowler)
- Delete a high-level test that adds no confidence beyond the lower ones. Reason: every test costs to write, read, run and change. (one witness: Fowler)
- Limit end-to-end and UI tests to the few journeys that carry the core value. Reason: they cost most to keep. (one witness: Fowler)
- Test observable behaviour through public interfaces (return values, errors, readable state, effects on outside systems), not internal call sequences. Reason: a refactoring should not break tests. (Fowler, Lauren Tan)
- Skip trivial code such as plain getters and setters. Reason: a test of it adds cost and no confidence. (one witness: Fowler)
- Test each boundary (database, files, external API) with a focused integration test and stub third parties. Reason: realistic and still isolated. (one witness: Fowler)
- Use consumer-driven contract tests between separately deployed services. Reason: a breaking change shows before deploy. (one witness: Fowler)
- Treat test code as production code: one condition per test, arrange-act-assert, readable before DRY, and wait for the third repeat before extracting. Reason: tests must be maintained too. (Fowler, Google)
- Run fast tests first in the pipeline and slow ones later; fix a broken build at once and keep the build fast. Reason: feedback soon after the change. (one witness: Fowler)
- Write comprehensive automated tests with the code, runnable with one command and run often. Reason: assume non-trivial code without tests is broken. (Fowler, Google)
- Make sure a test fails when the code is broken and gives no false alarm when the code changes. Reason: a test that cannot fail proves nothing, and a coverage number does not show it. (Google, Fowler, Lauren Tan)
- Derive each expected value from the requirement, never from the code under test or from data the test built itself. Reason: such a test still passes when the behaviour breaks. (one witness: Lauren Tan)
- Use coverage to find untested parts, not as a target; judge enough testing by few escaped bugs and by fearless change. Reason: a target is met by weak tests. (one witness: Fowler)
- Add tests before refactoring code that has none. Reason: they show the behaviour is unchanged. (Google, Fowler)
- Order work as small units that each end in a state that can be checked, the failing test before the fix, and go on only when the current unit passes. Reason: the sequence then proves the work to a reviewer. (one witness: Lauren Tan)
- Before calling work done, check the real thing: run the feature, read the actual value, inspect the diff, by a script that can be run again where one can be written. Reason: a proxy such as a clean compile or a self-report does not show that it works. (one witness: Lauren Tan)


## Changes and code review (Google Engineering Practices)
- Approve a change once it clearly improves the overall health of the code, even if not perfect; seek continuous improvement, not perfection. Reason: nothing improves if nothing is submitted. (one witness: Google)
- Never merge a change that worsens code health, except in an emergency. Reason: codebases decay by small decreases. (one witness: Google)
- Make each change one small, self-contained thing that lands on its own; Google gives about 100 lines as usually right and 1,000 as too large, and counts the number of files too. Reason: quicker, fuller review, fewer bugs and easy rollback. (Google, Lauren Tan)
- Integrate to the mainline every day. Reason: small, frequent integrations hurt less than large rare ones. (one witness: Fowler)
- Put a use of any new API in the same change. Reason: reviewers can judge the design. (one witness: Google)
- Decide on technical facts and data, not preference; where several approaches are valid, accept the author's. Reason: design rests on principles. (one witness: Google)
- Review design first, then function, complexity, tests, naming, comments, style and docs, looking at every line in its context, and say what was done well. Reason: reading only the changed lines misses its place in the whole. (one witness: Google)
- Update the docs in the same change as the behaviour. Reason: docs stay true. (one witness: Google)
- Write the description as what changed and why, with an imperative first line that stands alone. Reason: it is a record that readers will search for years on. (one witness: Google)


## Documenting architecture
- Record each significant decision as an architecture decision record: the context, the decision, its consequences and trade-offs, and its status. Reason: the record lets people years on see why the system is as it is, and writing it clarifies thought. (one witness: Fowler)
- Keep each record short, one file per decision, in the code's repository (for example doc/adr), in plain markup. Reason: it stays versioned and findable. (one witness: Fowler)
- Never edit an accepted record: supersede it with a new one and link them. Reason: the log shows how long each decision governed. (one witness: Fowler)


## Reducing cost without losing quality
- Choose the simplest design that meets the requirement: a modular monolith, no speculative feature, the smallest change. Reason: the cost of build, delay and carry falls and quality is unchanged. (Fowler, Lauren Tan)
- Review for design and complexity first, and leave polish optional. Reason: nits cost author time and do not change health. (one witness: Google)
- Remove duplicated tests and keep tests low in the pyramid. Reason: the suite runs faster at the same confidence. (one witness: Fowler)
- For work that is not trivial, build the smallest script that does it or proves it, safe to run again, and never a framework. Reason: a reviewer can run the tool again. (one witness: Lauren Tan)


## Rulings
- Fowler says pay old debt gradually; Google says clean new complexity before merge. Both stand, one for old code, one for the change. Ground: they cover different code, so the earlier steps leave no conflict.
- Lauren Tan accepts planned, scoped and reversible breakage between the declared phases of a rewrite; Fowler keeps behaviour the same at each refactoring step and mends a broken build at once. Keep the mainline working: confine such breakage to a branch, between phases declared beforehand, and verify in full at the end. Ground: the course that is easier to undo.
- Google and Fowler keep a comment that explains why; Lauren Tan deletes it, unless it is one of her five kinds. The file follows Lauren Tan. Ground: the owner's word, 2026-12-11.


## Changed since last refresh
- Seats changed at the owner's word, 2026-12-10: Lauren Tan sits and is locked, and Azure leaves. The owner asked that the least important seat go; Azure was chosen because most of its points concerned large distributed systems, which the rulings here already set aside until load demands them and which the cloud file covers. Fowler and Google stay, chosen by an agent and open to challenge.
- Read today: all 24 principle skills of pstack, each whole, at the commit named under Sources. Fowler's and Google's pages were not fetched again; their points are carried from 2026-11-30.
- Every heading is kept. "Designing for production (proportionate)" now holds running and measuring: observability, automation, idempotent operations, shared state and measured numbers.
- New from Lauren Tan, 19 points: subtract before adding, data shape first, redesign for a new requirement, guards at boundaries, the domain as a data structure, types, one source of truth, migrate callers and delete, idempotent operations, shared state, explaining a number, reader load, the smallest change, root causes, attacking the premise, expected values from the requirement, verifiable units, proof on the real thing, and the smallest script. She is added as a witness to seven points other seats held.
- Dropped with Azure, 14 points only it held, none found in the 24 principle skills or (by the reading of 2026-11-30) on Fowler's or Google's pages: design from a business requirement; loose coupling by name; domain knowledge kept out of gateways; fitness functions; independent deployment; design for failure; fault injection; fitted redundancy; session stickiness; minimising coordination (its idempotence is now Lauren Tan's point); managed services and identity; failure-mode analysis; which decisions earn a record; layered diagrams. Two rulings that settled Azure against the others went with it. Of the nine points Azure shared with Fowler, two now rest on Fowler and Lauren Tan and seven on Fowler alone.
- Left out, as belonging to other files: her principles on agents (context window, not blocking on the human, encoding lessons in structure). Her `tdd` skill and playbooks were not read for this file.
- Her product principles are no longer left out. Competing prototypes now live on the main domain principles page as step 9. Experience first has its code side here, as the new point to justify every option and flag and choose a good default.
- Comments, at the owner's word, 2026-12-11: Google's point to write comments that explain why is replaced by Lauren Tan's rule from her `no-comments` skill and `comment-sicko` reviewer: five kinds of comment stay, code that needed one is reshaped, and a "do not remove" comment becomes a check. A ruling sets Google and Fowler aside. Fowler's Comments page was read and the point it makes, that a comment can explain why, is the one set aside; no other page was read again, so "Last refreshed" stays as it was.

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
- https://github.com/cursor/plugins/tree/688d288e21005376939854000797bc10a8930d48/pstack/skills (read 2026-12-10; the 24 folders named principle-*, the skill file of each read whole)
- https://github.com/cursor/plugins/blob/69cc6836c79e0fe9ec02748f638d76b2caf0f554/pstack/skills/no-comments/SKILL.md (fetched 2026-12-11)
- https://github.com/cursor/plugins/blob/69cc6836c79e0fe9ec02748f638d76b2caf0f554/pstack/agents/comment-sicko.md (fetched 2026-12-11; the reviewer of that skill)
- https://www.informit.com/articles/article.aspx?p=2952392&seqNum=24 (fetched 2026-12-11; Fowler, Bad Smells in Code, the Comments page)
