# Blueprint

Every change gets a blueprint. Write down what the design settled, get the owner's one approval, then cut the tickets. Ask nothing new here, except his pick of a version: if a decision is missing, go back to `references/design.md` for it.

## Show the competing versions

After he confirms the decisions, show exactly three competing versions that differ in a way that matters, by step 9 of `domain-principles`: mock-ups where the work has a screen, prototypes where it makes an architecture decision with no precedent. Use whatever the session has for showing a design, and ask which he wants, by "Asking for the owner's word" in `SKILL.md`. Keep the one he picks where a later session can open it: the reviewer will compare the built work with it. Where the work has neither, this step is left out.

A prototype is code that runs and tries one way of doing the thing: small, run by you so that you show what it did, and kept where the repo's conventions say, or else in a folder of its own beside the work. A written description, a README or a list of bullets is not a prototype, and neither is a mock-up of a screen. It exercises the real thing its way depends on (the real browser, database, service or file system), never a stand-in written to behave as expected, and it reports only what the run showed. Where the real thing cannot be reached in the session, the comparison says so of that version and marks what it claims of it as unproven, never presenting a stand-in's result as the thing's. Show the three side by side with what each did when run and what picking it commits the build to: what else must be built or run because of it. Make the three differ in the need he stated, not in a way that breaks it. The owner's pick among them settles the architecture decision; it is never settled by a question or by you.

Work with both a screen and such a decision owes both. Show the prototypes first. His pick fixes what the screen can do, so mock-ups drawn before it may be wasted, and six things at once weary him. Then show the mock-ups of the screen, built on the picked architecture, as a second round. Both picks go in the blueprint.

When he asks for changes, show only the versions he named, changed as he asked, and ask whether he wants that version. When he asks for three new versions, show three new ones. Repeat for every request, until he picks a version. Write the blueprint only then.

## Write it

Read the repo's own rules before writing (its `CLAUDE.md` and the like). They win over Wright's defaults on branches, commits, pull requests, checks and who may merge, so the slices name each pull request where the rules force more than one. They cannot loosen the criteria or the loop's limits.

One document, in this order:

1. `## What and why`: the problem and the change, as the one who will use it sees them.
2. `## Decisions`: each decision from the design, with its reason in a line, and, where there is a mock-up or prototype, each version he picks goes after the numbered decisions, never inside one, on a line that holds only `Pick: ` and a link to the version that a later session can open (a URL, not a path on one machine). A change that needed none of his decisions has no design: its Decisions section says "none".
3. `## Criteria`: numbered from C1, each on one line as `- **C1.** text`. A criterion is one behaviour that someone can observe and a test can check, worded so that a builder who reads nothing else knows when it is met. Every behaviour the owner settled on becomes a criterion.
4. `## Where each criterion is tested`: for each criterion, the boundary where a test will observe it, such as a command, a page, a public function or a check. Take the highest boundary that serves, and one the repo already tests at where there is one. Name the boundary, never a file path, since paths go stale. Give every criterion one line, `- C1: tested through <what>`, chosen by step 8 of `domain-principles`: the cheapest check that fails without the change.

   Every criterion names one of four proofs:
   - a code test;
   - an existing eval case, changed to show the behaviour (an existing case comes before a new one);
   - one new eval case, named in the blueprint, only where no existing case can show the behaviour;
   - the reviewer's reading, for what no test can measure.

   A criterion about an agent's conduct (what it loads, reads, asks or does) takes an eval case, never a test that reads a skill's prose for exact sentences: such a test fails on a rewording and passes when the agent ignores the rule. Where the blueprint names a case to run, it states the spending cap for it.
5. `## Slices`, at the foot: the tickets to cut and what blocks what, a line each as `- T1: title (C1, C2). Blocked by: none`.

A slice is a thin cut through every layer the change touches: when it is done, something works from end to end and can be checked by itself. Size each slice for one fresh context: a builder who starts with nothing but the ticket finishes it. A slice is blocked only by slices that truly gate it. Every slice carries at least one criterion; work that only prepares the ground rides with the first slice that needs it.

## Get his approval

Show him the whole blueprint in one message, never a summary, and say whether you would approve it. He approves it once. Change it as he asks until he does.

## File it and cut the tickets

After his yes, ask nothing more:

1. **Draft.** In a new folder outside the repo, write the blueprint to a file, and each slice to its own file as a ticket: `T1.md`, `T2.md` and so on, in the form the skill's Tickets section gives, with `- T1` or `- none` under its "Blocked by". Copy each criterion into its ticket word for word, and under `## Tested through` the blueprint's line for each of its criteria, word for word: the builder reads only the ticket, and he approved only these words. Where the blueprint has a `Pick: <link>` line, copy it into each ticket that builds the screen or the architecture.
2. **Check.** Run `python3 -I <skill folder>/scripts/check_tickets.py BLUEPRINT.md T1.md T2.md`, and mend the drafts until it prints "ok". It fails a criterion that is in no ticket or has been reworded, a blueprint criterion with no "tested through" line, a ticket that lacks that line word for word for any of its criteria, a blueprint `Pick:` line that no ticket carries, a ticket with no criterion, and tickets that wait on each other in a ring.
3. **File the blueprint** as an issue labelled `wright-blueprint`.
4. **File the tickets** as issues labelled `wright-ticket`, blockers first, so that each names its blockers by issue number. Start each body with the line `Blueprint: #N`. For each ticket blocked by an issue in another repo (`owner/repo#N` under its "Blocked by"), comment `Waited on by: <this repo as owner/repo>#<the ticket's number>` on the issue waited on, so that the repo that finishes the work knows who waits; when that repo's run ends, its end step reads these comments and starts this repo.
5. **Link them.** Comment on the blueprint's issue with the list of its tickets.
6. **Hand the build to the workflow.** The session leads no build.
   - Add the label `wright-ready` to the blueprint's issue. That starts the build workflow, `.github/workflows/wright.yml`, in the repo.
   - Check that a run has begun, or is waiting its turn behind another build: `gh api "repos/OWNER/REPO/actions/runs?event=issues&per_page=5"`.
   - If none began, try one start by hand: `gh api -X POST repos/OWNER/REPO/actions/workflows/wright.yml/dispatches -f ref=BRANCH`, with the repo's default branch. If that fails too, tell him no run started and why.
   - Otherwise tell him the workflow has the build, and stop.
   - **A repo without the caller file** (`.github/workflows/wright.yml`): say so, then read `references/build.md` and lead the build in the session. The pull request adds the caller file (the short file in the README of `foundations`, which calls `faadiallop/foundations/.github/workflows/wright-build.yml@main`) and names the secret he must save in the repo: `CLAUDE_CODE_OAUTH_TOKEN`.
