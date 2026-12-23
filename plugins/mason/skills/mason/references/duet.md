# Duet

Everything that differs when the session runs in Claude Duet is here. The rest of Mason holds as written; where this file and another of Mason's files differ, this file governs in Duet.

## Who builds

The kind of work decides, by the merge rule in the `domain-principles` skill ("Who merges a change"):

- **Machinery goes to Mason's workflow on GitHub.** File it and hand it over by all six steps of "File it and cut the tickets" in `references/blueprint.md`, then stop. Every build in Apologetics-Bootcamp goes this way, since the rule counts that repo as machinery in full.
- **Meaning, and work that holds both, is built by Duet itself,** in a background task, by the rest of this file. No paid workflow run is started for it.
- Where the owner says where a piece of work is to run, such as in Duet or on his own machine, his word decides.

## The note when a workflow's build is over

He gets one short note in Duet when a build he handed to the workflow is over. Watching the pull request cannot give it: there is none yet at the hand-over, and a run that dies early never opens one.

- **At the hand-over the main chat sets one hourly check** for this blueprint, with `mcp__claude-code-remote__create_trigger`; a background task asks the main chat for it. Its prompt stands by itself: the repo, the blueprint's number, when it was handed over, and the rest of this section. When you show the blueprint, say that his yes also starts this check.
- **Each check looks for the build:** a run of `mason.yml` since the hand-over whose `build` job was not skipped. Every change of a label starts a run that ends at its gate; those are not the build. A build that waits its turn or runs is under way, and so are the workflows its merge into the repo's branch started: say nothing.
- **It is over** when the pull request is merged and those workflows have ended; when `mason-bench` is on the blueprint or a ticket, or the pull request waits on him; or when the build job ended with none of these. No build job three hours after the hand-over, with no other build ahead of it, is a stop too.
- **Then it posts the note and ends itself** (`pause_this_routine`). The note is a few lines: what merged, how the tests went, and what it cost, from `total_cost_usd` in the build job's log and the cost in each paid test's summary. Any end but a clean merge comes first: say in the first sentence that it failed, stopped or waits on him, and what he can do.

## Reach the repos

- Attach each repo the work touches with `mcp__claude-code-remote__add_repo` before the first read of it, and with `access: "push"` before the first write (a push, an issue, a label, a comment, a pull request). Reason: a Duet session reaches only the repos attached to it.
- When the skill folder is not on disk, the ticket check runs from a clone of `foundations`: attach `faadiallop/foundations`, clone it into a new folder outside the work's repo (`git clone --depth 1 https://github.com/faadiallop/foundations <folder>`), and run `python3 -I <folder>/plugins/mason/skills/mason/scripts/check_tickets.py BLUEPRINT.md T1.md T2.md`. File no ticket until it prints "ok". Remove the clone afterwards.

## One approval

- The owner's one approval of the blueprint covers filing its issues, pushing, and opening the draft pull request. After it, do all three without asking again. Duet's own rules decide what counts as that approval; it need not be typed.
- It does not cover the merge. Who merges follows the merge rule in the `domain-principles` skill ("Who merges a change"): machinery merges once every check on the pull request has passed; meaning waits for his yes, and his approval of the blueprint is not that yes.

## Filing a blueprint that Duet builds

Take steps 1 to 5 of "File it and cut the tickets" in `references/blueprint.md` as written, except that the blueprint's issue is filed with the label `mason-bench` on it from the start. Then, in place of step 6:

- Add no `mason-ready` label and start no workflow by hand. Reason: either starts a paid build, while adding `mason-bench` starts nothing.
- Start a background task in Duet that builds it, by "The build in Duet" below. Its brief names the repo and the blueprint's issue, quotes the owner's approval as he gave it, and says to load the `mason` skill and read `references/build.md` and this file. Tell the owner the build is under way in that task, and stop.

## Putting a bench item back

Answers to the bench are taken as `SKILL.md` says, last step included, for work the workflow builds. An item is Duet's when a pull request from `duet/b<N>` belongs to it ("The work's branch" below). For those, the last step differs:

1. Write his answer on the issue as a comment, first.
2. For a change, edit the ticket as he said; for a drop, close it as not planned.
3. Leave `mason-bench` on. Reason: taking it off starts a paid build in the workflow.
4. Where the answer sends work to be built or reviewed again, such as a retry or a changed ticket, start a background task that carries it out by "The build in Duet" below. A drop needs no task.

## A writing review

When a review of writing (`references/review.md`) runs in a background task, the session he talks to:

- Says, in the line that tells him the review has started, how the first pass goes: each note gets a short acknowledgement, and the notes are taken together once he says he is done. That line carries the voice-mode notice if it is due. Reason: his first note can come before the review is ready.
- Passes the review's ready line on to him whole, in the conversation he is in, as soon as it comes. Reason: on a call his notes are answered from that conversation alone, and the line that started the review and this one are what tell it to keep to short acknowledgements.

## The work's branch

The work's branch is `duet/b<N>`, where N is the number of the issue that carries `mason-bench` for it: the blueprint's, when Duet filed the blueprint; the bench item's, when Duet takes up an answer from the bench. Reason: the bench reads an open draft from `duet/b<N>` as Duet's work on item N.

- Cut it from the work's own branch where an earlier run left one (`mason/b<blueprint>` or `duet/b<blueprint>`); otherwise from the branch the repo's instructions name for changes, or else from its default branch.
- Open a draft pull request from it at once, into that same branch for changes (or the default): `gh api repos/OWNER/REPO/pulls -f title=... -f head=duet/b<N> -f base=... -f body=... -F draft=true`. If the branch has no commit beyond its base, push an empty commit first (`git commit --allow-empty`), since GitHub opens no pull request without one.
- Where an older Duet draft of the same work is open, close it with a comment naming the new one, since the new branch carries its commits.

## The build in Duet

The background task leads the build by `references/build.md`, with these changes:

- **Branches:** the work's branch is `duet/b<N>`, as above, and each ticket's is `duet/t<ticket number>`, in place of `mason/b` and `mason/t`.
- **Marking a ticket:** mark a ticket it starts with a comment giving the UTC time, and nothing more. Never add `mason-building` or `mason-ready`. Reason: the stop script benches every ticket labelled `mason-building` when another workflow run ends, and `mason-ready` starts one.
- **Paid checks:** before starting the reviewer, attach `faadiallop/mason-test` with `access: "push"`, since starting its workflows is a write. Add two lines to the reviewer's brief: start the paid checks with the session's own GitHub access (plain `gh api`, with no `MASON_START_TOKEN`, which a Duet session lacks), and keep them under the blueprint's cap, never more than $8. They are the same cases and the same grading as Mason's reviewer runs in the workflow: `eval-branch.yml` with the changed plugin's cases that exercise the part the change touches and any new case the blueprint names, and the routing cases (`evals/routing/`) only when the change touches a skill's `description` or the entry point's routing table.
- **The pull request:** the draft is already open. Bring its title and body to the form "The pull request" in `references/build.md` gives (`gh api -X PATCH repos/OWNER/REPO/pulls/NUMBER`), with its `Closes #N` lines. When the last review raised nothing that must be mended, mark it ready: `gh api -X POST repos/OWNER/REPO/pulls/NUMBER/ccr/ready_for_review` (a Duet session has no GraphQL, which GitHub's own call for this needs). Watch it with `mcp__claude-code-remote__subscribe_pr_activity`, so that its checks and its merge reach the task. Then merge it, or wait for his yes, by the merge rule.

## After the merge

When a Duet pull request is merged into a branch other than the repo's default (such as `next`), the Duet session that learns of the merge, from the pull request's activity or from the owner, closes the blueprint and each ticket its body names with `Closes #N`, each with a comment naming the merge commit. Reason: GitHub closes linked issues only on a merge into the default branch. This is the one place a session closes a blueprint or a ticket that the owner did not drop.
