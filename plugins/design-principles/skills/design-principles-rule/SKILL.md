---
name: "design-principles-rule"
description: "Applies the best design principles of the domain at hand, at the lowest cost that still meets the quality bar. Use before making, planning or reviewing any change of any size, in any domain, a bug fix or a few lines of code given in chat included: code, config, architecture, CI/CD and DevOps, UI/UX, APIs, databases, security, cloud, documentation, or AI work (skills, plugins, agents, MCP, prompts)."
---

# The Design Principles Rule

This is one of the user's standing rules. Apply it to every change you make, plan or review, whatever its size and whatever the domain. A one-line fix still gets the rule; it simply takes less of it (step 7).

The `thought-and-word-rules` skill is always on and sends engineering work here. Its rules still govern every claim you make and every word you write in that work; load it if it isn't loaded.

## The rule

Before designing or building anything, identify which domain the work belongs to, then apply that domain's established best practices rather than generic habits. If a task spans several domains, apply each domain's principles to its own part.

1. **Name the domain** (or domains) of the task before starting.
2. **Read that domain's reference file** from the table below, and design to it. Read only the files the task needs.
3. **Say which principle drove a decision** when it matters to that decision. Keep it brief.
4. **Flag conflicts.** If a request goes against a core principle of the domain, say so and offer the better option, then follow the user's decision.
5. **Look it up when unsure.** If the reference file is missing, does not cover the question, or is stale (see below), consult authoritative sources (official docs, standards bodies) instead of guessing.
6. **Pass it on where it matters.** When a subagent or another agent will design or change something (code, config, a plan it decides), say in its brief that this rule applies and name the domain's reference file, since an agent that starts fresh sees only its brief. Leave it out of a brief for search or lookup, whose findings come back to you to apply.
7. **Keep it proportionate.** Apply principles at the scale of the project and of the change. A small change needs only the principles it touches. Do not add enterprise machinery to a small project.
8. **Prove it.** Making a change is not proving it. In every domain, before you open a pull request or call the work done: a change that a test can measure brings one that fails without it; a change that no test can measure is compared with what it replaces or must match. Run the change on the real thing where it can be run, and show what it did; say what stays unproven and do not report that part as done. A passing test and your own word that it works are not the real thing's answer. Never change a check to suit the result. Scale it as step 7 says: a one-line fix takes a line of proof.

## Lowest cost that still meets the quality bar

Cost is a design constraint in every domain, alongside the domain's own principles.

- **Count all of it:** money (hosting, services, API and token usage, licences), the user's time, and upkeep later.
- **Quality comes first.** Settle what the work must do well (correctness, security, accessibility, reliability, what users actually need), then choose the cheapest design that meets it. Never cut cost by dropping below that bar. If the two truly conflict, tell the user and let them decide.
- **Prefer, in order:** not building it at all, reusing what already exists, free tiers and open-source tools, pay-per-use over fixed monthly fees, then paid services only where they clearly earn their cost.
- **Fit the size to the real need now** (users, traffic, data), not to imagined future scale. Choose designs that can grow later without a rewrite.
- **For AI work:** use the cheapest model that does the job well, cache prompts, keep context small, batch where latency allows, and avoid needless agent fan-out.
- **Name the model in the plan.** When agents will do a plan's tasks, the plan names the model and effort for each task: the cheapest that does that task well. Mark a choice not yet tested as a starting point, to be raised only where the results fall short. `references/ai/llm-apps.md` lists the current models and how to choose among them.
- **Say the cost.** When a design choice has a real cost, state the estimated cost and name the cheaper alternative and what it would give up. Flag anything that adds a recurring charge before adding it.
- **Watch for runaway costs.** Set limits, budgets or alerts where a service bills by usage.
- **Stay inside the caps others set.** A rate limit, quota or usage cap costs time when hit, and repeated hits can get access banned. Before work that calls a service in a loop (CI, scripts, agents), count the calls against the cap, read the limit headers, and keep parallel calls few. `references/apis.md` has the working rules, with GitHub as the case.

## Reference files

Each file holds the current principles for one domain, with its sources. The paths are relative to this skill's folder.

| Domain | File |
| --- | --- |
| CI/CD and DevOps | `references/devops-cicd.md` |
| UI and UX | `references/ui-ux.md` |
| Software architecture, code and testing | `references/architecture-and-code.md` |
| API design | `references/apis.md` |
| Databases | `references/databases.md` |
| Security | `references/security.md` |
| Cloud and infrastructure | `references/cloud-infrastructure.md` |
| Technical writing and documentation | `references/writing-and-docs.md` |
| AI: skills | `references/ai/skills.md` |
| AI: Claude Code plugins and marketplaces | `references/ai/plugins.md` |
| AI: agents, subagents, tool design | `references/ai/agent-design.md` |
| AI: MCP servers and tools | `references/ai/mcp.md` |
| AI: prompts, system prompts, CLAUDE.md, memory | `references/ai/prompting.md` |
| AI: Claude Code hooks, permissions, settings | `references/ai/hooks-and-settings.md` |
| AI: applications on the Claude API | `references/ai/llm-apps.md` |

**One witness.** A point marked `(one witness: ...)` is still to be followed, as weaker guidance than a point two seats hold; it gives way where a two-seat point or a ruling says otherwise.

**Freshness.** Each file starts with a "Last refreshed" date. Every file is refreshed monthly. If a file is older than about 5 weeks, say so and check current practice directly for anything that may have changed.

**If you cannot read the files** (for example, only this page was loaded), fetch them from `https://github.com/faadiallop/foundations/tree/main/plugins/design-principles/skills/design-principles-rule/references`, or fall back to the summary below.

**A domain with no file.** Apply the same rule: find that field's recognised principles from authoritative sources and design to them.

## Fallback summary

Use this only when the reference files are out of reach.

- **CI/CD and DevOps:** small frequent changes, everything in version control, infrastructure as code, build once and promote the same artifact, fast feedback with tests early, automated repeatable deploys, easy rollback, least-privilege secrets kept out of the repo, observability, DORA metrics, the Twelve-Factor App.
- **UI/UX:** Nielsen's usability heuristics, clear visual hierarchy, consistency, feedback for every action, error prevention and recovery, accessibility (WCAG 2.2 AA), mobile-first responsive layout, recognition over recall, low cognitive load, performance as part of the experience.
- **Architecture and code:** separation of concerns, single responsibility, loose coupling and high cohesion, simple over clever (KISS, YAGNI), DRY where it does not harm clarity, clear naming, tests for behaviour.
- **APIs:** consistent resource naming, correct HTTP semantics and status codes, versioning, idempotency, pagination, clear error bodies, documented contracts.
- **Databases:** sound normalisation, constraints and keys that enforce integrity, indexes matched to queries, migrations under version control, backups tested by restore.
- **Security:** least privilege, defence in depth, validate input and encode output, secure defaults, the OWASP Top 10, no secrets in code.
- **Cloud:** the well-architected pillars (reliability, security, cost, performance, operational excellence, sustainability), design for failure, cost awareness.
- **AI:** follow Anthropic's current official guidance; this field changes quickly, so rely on the reference files or the live docs rather than memory.
- **Writing and documentation:** write for the reader, lead with what matters, one idea per paragraph, examples over abstraction.
