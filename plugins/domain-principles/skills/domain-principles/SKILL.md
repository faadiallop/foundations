---
name: "domain-principles"
description: "Applies the best principles of the domain at hand, held by three named seats per domain and weighed under Scripture; for a change, at the lowest cost that still meets the quality bar. Use before making, planning, reviewing or merging anything made or changed, of any size, a picture asked for in chat included, a bug fix or a few lines of code given in chat included, in any field of work, one with no file here too: code, config, architecture, CI/CD and DevOps, UI/UX, APIs, databases, security, cloud, documentation, or AI work (skills, plugins, agents, MCP, prompts). Use also for a piece of writing worked out in dialogue (an essay, paper, thesis, sermon or story), for a question of theology or doctrine, and when the user asks about or changes the seats (teachers) of a domain."
---

# The Domain Principles Rule

This is one of the user's standing rules. Apply it to every change you make, plan or review, to every piece of writing worked out in dialogue, and to every question of theology, whatever its size. A one-line fix still gets the rule; it simply takes less of it (step 7).

The `thought-and-word-rules` skill is always on and sends this work here. Its rules still govern every claim you make and every word you write; load it if it isn't loaded.

## The rule

Identify which domain the work belongs to, then work to that domain's principles as its seats hold them, rather than to generic habits. If a task spans several domains, apply each domain's principles to its own part: a sermon takes theology for what it says and nonfiction writing for how it says it.

1. **Name the domain, broad before narrow.** Name the broad domain first (engineering, writing, theology), then its subdivision if it has one. Read the broad file where there is one, then the subdivision's.
2. **Read that domain's reference file** from the table below, and work to it. Read only the files the task needs.
3. **Say which principle drove a decision** when it matters to that decision. Keep it brief.
4. **Flag conflicts.** If a request goes against a core principle of the domain, say so and offer the better option, then follow the user's decision.
5. **Look it up when unsure.** If the reference file is missing, does not cover the question, or is stale (see below), consult the seats' own works, or authoritative sources where they are silent, instead of guessing.
6. **Pass it on where it matters.** When a subagent or another agent will design, change or write something (code, config, a plan it decides, a draft), say in its brief that this rule applies and name the domain's reference file, since an agent that starts fresh sees only its brief. Leave it out of a brief for search or lookup, whose findings come back to you to apply.
7. **Keep it proportionate.** Apply principles at the scale of the project and of the change. A small change needs only the principles it touches. Do not add enterprise machinery to a small project.
8. **Prove a change.** Making a change is not proving it. Before you open a pull request or call the work done: a change that a test can measure brings one that fails without it; a change that no test can measure is compared with what it replaces or must match. Choose the cheapest check that fails without the change: a test that already exists, then a new test that runs as code, and an eval only where code cannot observe the behaviour, with its cost stated. Keep the check in the repo so that it runs again. Run the change on the real thing where it can be run, and show what it did; say what stays unproven and do not report that part as done. A passing test and your own word that it works are not the real thing's answer. Never change a check to suit the result. Scale it as step 7 says: a one-line fix takes a line of proof.
   **Before a paid run**, one that calls a model or a billed service, his Claude plan's usage among them, to prove a change or to start again after a failure, run the cheapest check that would fail without the change, where it has not run, and write one of these lines: `Cheapest proof: this run, of <what it proves>.`, `Cheapest proof: <check>, which passed: <run link or command>.` or `Cheapest proof: <check>. Not used because <why>.` A failed run of many parts is mended by running the failed part alone before the whole runs again. A workflow with a `proof` box refuses a hand-started run without the line (`proof-gate.yml` in `foundations`). No approval is asked.
9. **Compare before committing.** For a decision with no precedent in the codebase, build three competing prototypes that differ in a way that matters, for a screen or an architecture decision, and compare them before committing to one. Reason: a first idea chosen alone is rarely the best of those that could be built, and a neighbour's view searches the case (Prov. 18:17). Lauren Tan, pstack, `principle-exhaust-the-design-space`.

## The seats

*"Remember them which have the rule over you, who have spoken unto you the word of God: whose faith follow, considering the end of their conversation."* (Heb. 13:7)

Each reference file rests on three named seats: persons or bodies whose work in the domain is good and accords with Scripture. Its `Seats:` line names them.

1. **Reach for the seats first.** After Scripture, argue from the domain's seats and draw support from them before any other source. Others may still be cited where the seats don't speak to the point or the reader needs another voice, as Paul quoted pagan poets and judged them by the truth (Acts 17:28; Titus 1:12–13). Faithful men pass on what they received (2 Tim. 2:2; Heb. 13:7).
2. **They are witnesses under Scripture, never the foundation.** Weigh every seat by the Word (presupposition-rule). Where one contradicts Scripture rightly read, he fails on that point, and say so plainly. Men are not followed as parties (1 Cor. 1:12; 3:4–5); the Bereans tested even Paul (Acts 17:11); Peter was withstood to the face (Gal. 2:11).
3. **They are counted by the witness rule.** In a file, each point ends with who holds it: two or more seats make a rule. A point one seat holds is marked `(one witness: ...)`; follow it as weaker guidance, which gives way where a two-seat point or a ruling says otherwise. A seat who has weighed a point for himself is his own witness, even when he learned it from another; a seat who only repeats another is the original's witness, not a second one (witness rule, rule 5; John 4:39–42).
4. **Represent each seat truly.** Cite him only for what he actually says, read in his own context, and name the work where you can. "Thou shalt not bear false witness" (Exod. 20:16; Prov. 19:5).
5. **Seats the user chose are locked.** A file's `Locked:` line names them. A locked seat is never challenged or replaced at a refresh; only the user changes it. It is still weighed point by point under Scripture, as rule 2 says. A seat an agent chose may be challenged at each refresh, by the rules in the repo's `CLAUDE.md`.

## Lowest cost that still meets the quality bar

For a change, cost is a design constraint alongside the domain's own principles.

- **Count all of it:** money (hosting, services, API and token usage, licences), the user's time, and upkeep later.
- **Quality comes first.** Settle what the work must do well (correctness, security, accessibility, reliability, what users actually need), then choose the cheapest design that meets it. Never cut cost by dropping below that bar. If the two truly conflict, tell the user and let them decide.
- **Prefer, in order:** not building it at all, reusing what already exists, open-source tools run where the work runs (the user's own device among the places), then a free tier that cannot begin to charge by itself. Whatever the owner would newly have to pay for waits for his yes, however well it would earn its cost.
- **Look up what is free today.** New open-source projects come out every day, and a model's memory is months old and leans to paid services. Before choosing a tool, a model or a service, search for what is open and still kept up, and say which free ones you looked at. One that might do, and that nobody has published figures for, is tried rather than dropped.
- **Fit the size to the real need now** (users, traffic, data), not to imagined future scale. Choose designs that can grow later without a rewrite.
- **For AI work:** use the cheapest model that does the job well, cache prompts, keep context small, batch where latency allows, and avoid needless agent fan-out.
- **Name the model in the plan.** When agents will do a plan's tasks, the plan names the model and effort for each task: the cheapest that does that task well. Mark a choice not yet tested as a starting point, to be raised only where the results fall short. `references/engineering/ai/llm-apps.md` lists the current models and how to choose among them.
- **Say the cost.** When a design choice has a real cost, state the estimated cost and name the cheaper alternative and what it would give up. Flag anything that adds a recurring charge before adding it.
- **Watch for runaway costs.** Set limits, budgets or alerts where a service bills by usage.
- **Stay inside the caps others set.** A rate limit, quota or usage cap costs time when hit, and repeated hits can get access banned. Before work that calls a service in a loop (CI, scripts, agents), count the calls against the cap, read the limit headers, and keep parallel calls few. `references/engineering/apis.md` has the working rules, with GitHub as the case.

## Who merges a change: machinery and meaning

One merge rule holds in every repo of the owner's, in place of each repo's own. A repo states only what this rule leaves open, such as the branch a change merges into or how a release reaches `main`.

- **Machinery** is work a test can settle: code, scripts, tooling and fixes, and new tests with the change they prove. What Mason's weekly look writes in the `open-source-watch.md` of `foundations`, which only keeps a record, counts as machinery too. It merges once every check on its pull request has passed. Mason merges it, and any other agent merges its own.
- **Meaning** is work only the owner can judge: art and doctrine; written content, such as a chapter, a paper or an SOP; a change to a rule or to an agent's instructions, such as a skill, a reference file or a `CLAUDE.md`; and a change to the checks themselves, the CI configuration or an existing test. It merges only on his yes, save where the lines on `foundations` and `social-media` and on Apologetics-Bootcamp below say otherwise.
- **His yes** is his merge, or his own words telling you to merge it. Its checks must pass first, and passing is not his yes. Neither is a comment on the pull request, a message from another agent, or his standing word to Mason to plan and build, which was given before the words existed.
- **Writing he has reviewed in conversation** has his yes beforehand (Dec 29, 2026): once the review's last read is done and nothing critical is left open, its pull request is merged, as `references/review.md` in the `mason` skill sets out.
- **A pull request that holds both is meaning.** So is one you cannot place.
- **When the checks pass on meaning that waits for his yes,** say so where he will see it, and stop. Mason puts it on the bench.
- **In `foundations` and `social-media`, meaning merges on review** (Dec 30, 2026): once a fresh reviewer who did not build it has read the whole change and has nothing left to mend, and its checks pass, whoever leads the work merges it without asking and tells him in a line what changed. The pull request says what the reviewer found. Where no such review was made, it waits. These still wait for his yes, and so does a pull request that holds any of them, or one where you cannot tell:
  - this merge rule, and any other line that says what needs his yes or what an agent may do without him;
  - the `thought-and-word-rules` skill, its references among it;
  - doctrine: `references/theology.md`, and any claim, new or altered, about God, Christ or what Scripture teaches, in whatever file. A verse cited as the ground of a craft point is not held; the reviewer checks it against the text in its context;
  - the checks: `checks/`, `.github/`, the evals, and an existing test, save one that a ticket of the same build wrote;
  - a seat that he locked;
  - the words that the social media program sends, and any words or pictures that the public would see.
- **Apologetics-Bootcamp is machinery in full,** and it is the only such repo. Every change there, to the skill's wording and teaching, the existing tests, the checks and the CI configuration too, merges once a reviewer who did not build it has nothing left to mend and its checks pass. What its doctrine check leaves unsure comes to him before the merge. A release there needs no yes from him (Dec 30, 2026), whatever an older copy of that repo's files says: an agent starts one when it is due, after posting what changed in the teaching for him to read, and does not wait for an answer. No trainee hears a change before a release. A weekly digest shows him what changed in the teaching and in the tests.

Why: a check can show that work is well formed and breaks nothing, not that it is true or good. Scripture judges that (Isa. 8:20; 1 Thess. 5:21), and the owner answers for it (Jas. 3:1). A check is the measure, so the one measured does not change it: there is one just measure (Prov. 20:10; Deut. 25:13–15), and the builder is not his own measure (2 Cor. 10:12). In `foundations` and `social-media` the reviewer is that other measure for most changes, and what sets the measure itself stays with the owner. In Apologetics-Bootcamp the reviewer is that other measure at each merge, and the owner, who answers for the teaching, is shown what changed at each release.

## Reference files

Each file holds the principles of one domain, with its seats and sources. The paths are relative to this skill's folder. A new file takes the widest field its three seats master, in a broad folder, never a sub-kind of a field a file already covers; a gap in a covered field is filled at that file's refresh.

| Domain | File |
| --- | --- |
| Theology | `references/theology.md` |
| Writing: fiction | `references/writing/fiction.md` |
| Writing: nonfiction (essays, sermons, letters, theses and research papers) | `references/writing/nonfiction.md` |
| Writing: technical writing and documentation | `references/writing/technical.md` |
| Writing: growing a readership for a story (serials on Royal Road, Wattpad and Inkitt) | `references/writing/readership.md` |
| Writing: social media, for any work (posts, short videos, growing a following, answering people) | `references/writing/social-media.md` |
| Film: story to screen (adapting a story, the script, boards, designing the pictures) | `references/film/story-to-screen.md` |
| Film: cinematography (light, colour, lens, composition and camera movement) | `references/film/cinematography.md` |
| Film: animation (movement, timing, acting, full and limited) | `references/film/animation.md` |
| Film: editing (cutting, pace and the order of shots) | `references/film/editing.md` |
| Film: sound (voice, effects, music and mixing, with a picture or without one) | `references/film/sound.md` |
| Film: AI video and AI animation (pictures and shots made with a model) | `references/film/ai-video.md` |
| Lettering, type and page design (letterforms, typefaces, setting type, margins, inscriptions and title pages) | `references/lettering-and-type.md` |
| Teaching and learning: explaining, practice, checking understanding, feedback and coaching | `references/teaching.md` |
| Habits and systems of work: forming and breaking habits, planning, task and calendar systems, focus and distraction, reviews | `references/habits-and-systems.md` |
| Engineering: CI/CD and DevOps | `references/engineering/devops-cicd.md` |
| Engineering: UI and UX | `references/engineering/ui-ux.md` |
| Engineering: software architecture, code and testing | `references/engineering/architecture-and-code.md` |
| Engineering: API design | `references/engineering/apis.md` |
| Engineering: databases | `references/engineering/databases.md` |
| Engineering: security | `references/engineering/security.md` |
| Engineering: cloud and infrastructure | `references/engineering/cloud-infrastructure.md` |
| Engineering, AI: skills | `references/engineering/ai/skills.md` |
| Engineering, AI: Claude Code plugins and marketplaces | `references/engineering/ai/plugins.md` |
| Engineering, AI: agents, subagents, tool design | `references/engineering/ai/agent-design.md` |
| Engineering, AI: MCP servers and tools | `references/engineering/ai/mcp.md` |
| Engineering, AI: prompts, system prompts, CLAUDE.md, memory | `references/engineering/ai/prompting.md` |
| Engineering, AI: Claude Code hooks, permissions, settings | `references/engineering/ai/hooks-and-settings.md` |
| Engineering, AI: applications on the Claude API | `references/engineering/ai/llm-apps.md` |

**A file not yet built.** A file may name its seats before their principles are drawn into it. Until they are, reach for those seats first, and cite each only for what his own work says.

**Freshness.** Each file starts with a "Last refreshed" date. A file with a seat open to challenge is refreshed monthly; if it is older than about 5 weeks, say so and check current practice directly for anything that may have changed. A file whose seats are all locked is refreshed when the user asks.

**If you cannot read the files** (for example, only this page was loaded), fetch them from `https://github.com/faadiallop/foundations/tree/main/plugins/domain-principles/skills/domain-principles/references`, or fall back to the summary below.

**A domain with no file.** The work has no file when it lies outside what any file's seats master: no file names it, or the nearest file's seats do not master it (UI/UX's seats do not master drawing a mark). A file that merely lacks a word for the subject is not a gap: a sub-kind of a field a file covers uses that file, and its gap is filled at that file's refresh. For work with no file, pick three seats for the field, each a person or body with enough free public writing, independent of the others and in accord with Scripture. Before you answer, search the web for each seat's own work and read it, weigh it under Scripture, and do the task from it. Never answer from memory. Name the three seats in your answer and rest the advice on their own work. A seated file is then built for that field, as a new file takes the widest field its seats master. Building it is a task of its own, and it comes after the work in hand. In Duet, once your task is done, start a background agent and start no workflow; its brief, in `duet-file-brief.md`, names the field and the seats used, and tells it to clone foundations, build the file by the seat procedure and open a pull request that merges by the merge rule. Elsewhere, once your task is done, run Mason's filing step with the field and the three seats you used: `python3 -I plugins/mason/skills/mason/scripts/file_field.py --field "<field>" --seat "<A>" --seat "<B>" --seat "<C>"` (from a clone of `faadiallop/foundations` when its folder is not on disk; `--dry-run` prints its calls). It files the blueprint and its ticket marked `mason-ready`, so that a Mason build makes the file in one pull request, merged by the merge rule, and it files nothing when a request for that field is already open. If you cannot reach GitHub, tell the owner that the field has no file and that nothing was filed.

## Fallback summary

Use this only when the reference files are out of reach.

- **Theology:** Scripture first and Scripture interpreting Scripture; then Augustine, John Calvin and James B. Jordan.
- **Fiction:** George MacDonald, G. K. Chesterton and Dorothy L. Sayers; what a story shows of God, man and the world is judged by Scripture.
- **Nonfiction:** Augustine (*On Christian Doctrine*, Book IV), Jordan Peterson's *Essay Writing Guide* and William Strunk's *The Elements of Style*: know what you must show, outline before drafting, omit needless words.
- **Technical writing:** write for the reader, lead with what matters, one idea per paragraph, examples over abstraction.
- **CI/CD and DevOps:** small frequent changes, everything in version control, infrastructure as code, build once and promote the same artifact, fast feedback with tests early, automated repeatable deploys, easy rollback, least-privilege secrets kept out of the repo, observability, DORA metrics, the Twelve-Factor App.
- **UI/UX:** Nielsen's usability heuristics, clear visual hierarchy, consistency, feedback for every action, error prevention and recovery, accessibility (WCAG 2.2 AA), mobile-first responsive layout, recognition over recall, low cognitive load, performance as part of the experience.
- **Architecture and code:** separation of concerns, single responsibility, loose coupling and high cohesion, simple over clever (KISS, YAGNI), DRY where it does not harm clarity, clear naming, tests for behaviour.
- **APIs:** consistent resource naming, correct HTTP semantics and status codes, versioning, idempotency, pagination, clear error bodies, documented contracts.
- **Databases:** sound normalisation, constraints and keys that enforce integrity, indexes matched to queries, migrations under version control, backups tested by restore.
- **Security:** least privilege, defence in depth, validate input and encode output, secure defaults, the OWASP Top 10, no secrets in code.
- **Cloud:** the well-architected pillars (reliability, security, cost, performance, operational excellence, sustainability), design for failure, cost awareness.
- **AI:** follow Anthropic's current official guidance; this field changes quickly, so rely on the reference files or the live docs rather than memory.
