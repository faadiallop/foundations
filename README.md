# Foundations

Foundational plugins for Claude and other agents: standing rules that apply to all work, whatever the project.

This repo is a plugin marketplace. Each plugin is a folder under `plugins/`, holding one or more skills.

## Plugins

| Plugin | Skills | What it does |
| --- | --- | --- |
| [`auto-research-writer`](plugins/auto-research-writer) | [`auto-research-writer`](plugins/auto-research-writer/skills/auto-research-writer/SKILL.md) | For the owner's research library: an agent that researches and writes one paper per scheduled run, each its own pull request, from his starting papers and the papers he approves, taken as given, on new ground, with every claim agreeing with Scripture and the framework rethought only where a finding clashes with it, following the directions he sets, and pausing while papers await his review only if he sets a review limit. |
| [`domain-principles`](plugins/domain-principles) | [`domain-principles`](plugins/domain-principles/skills/domain-principles/SKILL.md), [`seat-review`](plugins/domain-principles/skills/seat-review/SKILL.md) (started only by the owner) | For any change, any piece of writing worked out in dialogue, and any question of theology: work to the principles of the domain at hand, as its three named seats hold them, weighed under Scripture; for a change, at the lowest cost that still meets the quality bar. Seats the owner chose are locked. It also holds the one merge rule for every repo: machinery merges once its checks pass; meaning (doctrine, writing, rules and CI) waits for the owner, though writing he has reviewed is merged when the review ends. Formerly `design-principles`. `seat-review`, when the owner asks for it, has the three seats of a work's domain each review it apart, makes the changes two or more agree on, and lists the points only one raised. |
| [`thought-and-word`](plugins/thought-and-word) | [`thought-and-word-rules`](plugins/thought-and-word/skills/thought-and-word-rules/SKILL.md) (the always-on entry point), with the full text of each rule in its [`references/`](plugins/thought-and-word/skills/thought-and-word-rules/references) (presupposition, witness, plainness, economy, chiasm) | For any thinking, writing, review or answer: rules founded on Scripture for how a claim is reached and how it is set down. The entry point gives each rule in working form and names the further skill each kind of work needs; each rule's reference file holds its full text. |
| [`mason`](plugins/mason) | [`mason`](plugins/mason/skills/mason/SKILL.md) | The owner's workbench, started by him (`/mason`, or by reviewing a piece of writing) or by his scheduled task: he gives an idea, and it sorts and orders it, settles the design, writes a blueprint that a fresh judge tries to turn down, cuts the tickets, and brings one pull request built by fresh builders and checked by a fresh reviewer. It asks him about one thing before it builds, a new cost; and it lists what waits on his answer ("what's on the bench?"). The build is handed to a workflow that leads it; builders run one after another. See its [README](plugins/mason/README.md). |

The domain principles rule comes with one reference file per domain in [`references/`](plugins/domain-principles/skills/domain-principles/references), grouped by broad domain, each naming its seats and sources:

- Theology (seats locked: Augustine, John Calvin, James B. Jordan)
- Writing: fiction, nonfiction, technical writing
- Film: story to screen, cinematography, animation, editing, sound, and AI video and animation (refreshed monthly)
- Engineering: CI/CD and DevOps, UI/UX, architecture and code, APIs, databases, security, cloud (refreshed monthly)
- Engineering, AI: skills, plugins, agents, MCP, prompting, hooks and settings, Claude API applications (refreshed monthly)

## Using it

**Through a Claude account (chat, desktop and cloud sessions).** This is the way that reaches every place Claude runs. In Claude, open Customize > Plugins > Add marketplace, give `faadiallop/foundations`, turn on "Sync automatically", and enable the plugins you want. Plugins enabled on the account load wherever that account is signed in, and follow this repo as it changes.

**Claude Code on one machine.** Add the marketplace once, then install the plugins you want:

```
/plugin marketplace add faadiallop/foundations
/plugin install domain-principles@foundations
/plugin install thought-and-word@foundations
```

A plugin installed this way stays on that machine. A cloud session starts from a fresh copy of a repo and brings none of the machine's plugins or settings with it, so use the account route for cloud sessions.

**Making the rules always apply.** One skill is the entry point: `thought-and-word-rules`. It holds the rules that apply to all work, and a table near its top names the further skill each kind of work needs (`domain-principles` for a change, a piece worked out in dialogue, or a question of theology). So only that one skill has to be made always-on, and a new kind of work needs only a new row in its table.

A skill loads when its description matches the task, which is usual but not certain. So:

- In Claude Code, the `thought-and-word` plugin's session-start hook notes that the entry point is in force.
- Hooks do not run in chat or on a phone, so there the account's own instructions for Claude should say: "Always apply my thought-and-word-rules skill."
- A subagent starts with only its brief. So the entry point tells agents to name the skills in the brief of a subagent whose work reaches the user as it stands (it edits files, decides, or writes for the user), and to leave them out of one that only searches or reads, whose findings come back to be used under the rules.
- To make every agent that works in a repo apply the rules every time (cloud sessions and CI included), add this to the repo's `CLAUDE.md` or `AGENTS.md`:

```markdown
## Foundations

Before any work here, read and apply
https://github.com/faadiallop/foundations/blob/main/plugins/thought-and-word/skills/thought-and-word-rules/SKILL.md
```

**Any other agent.** Point it at the `SKILL.md` files. The skills and their references are plain Markdown.

## How changes are checked

Two GitHub Actions check every pull request. The evals do not run here (see below).

- **Validate** runs [`checks/verify.py`](checks/verify.py), which tests that the repository holds together: the manifests, each skill's frontmatter, the tables and pointers, the hook, the eval cases and the workflows. It then runs `claude plugin validate` on the marketplace and each plugin. Run the same script before opening a pull request: `python3 -I checks/verify.py`.
- **Checks** runs main's own copy of the checks on the pull request's files, so a pull request cannot change the measure it is judged by. [`checks/README.md`](checks/README.md) is the map of the checks.
- **Where each kind of test runs.** Free checks (`python3 -I checks/verify.py`, and main's copy of `checks/`) run here, in the two Actions above, on every pull request. The eval cases in [`evals/`](evals) (19 routing cases, each graded only by free graders on the record of tool calls) are model calls on the owner's Claude subscription, so they run in the owner's private test repo, `faadiallop/mason-test`, which holds the token for them: the token in `foundations` is kept for the build workflow, and no eval runs there. There, `eval-branch.yml` runs main's content check on a branch of `foundations`, then the named cases once each, on one Sonnet model: a pass on that run passes a case, and after a miss it gets two more runs, both of which must pass. The safety case runs on its own, three runs that must all pass, when the runner itself changes, and an eval run waits until it has passed; `whole-run.yml` runs Mason whole (`story`, `screen`, `architecture`, `open-tickets`). Runs queue one at a time. Mason's reviewer starts them before the pull request. To start one by hand: `gh api -X POST repos/faadiallop/mason-test/actions/workflows/eval-branch.yml/dispatches -f ref=main -f 'inputs[branch]=<branch>' -f 'inputs[cases]=<case names>' -f 'inputs[cap]=<usd>'` (for a whole run, `whole-run.yml` with `inputs[branch]`, `inputs[runs]` and `inputs[cap]`), then read the result from the run's jobs and its artifact.

## Answering a review at once

[`.github/workflows/owner-review.yml`](.github/workflows/owner-review.yml) lets any of the owner's repositories answer his review within minutes. When he submits a review or comments on one of its pull requests, the workflow runs an answering agent at once in GitHub Actions ([`anthropics/claude-code-action`](https://github.com/anthropics/claude-code-action)) on his Claude subscription. How it answers is the same in every repository: a reply in each line comment's thread, then one summary comment in a fixed form whose hidden last line names the comments it answered, so later runs skip them. The caller says only what the agent does for that repository and which plugins it loads. The repository's scheduled tasks in Claude only draft; this only answers. The agents' own replies start nothing: the agent posts as the Claude app, and older replies carry Claude Code's footer. Each run uses the owner's Claude usage and the repository's Actions minutes.

To use it in a repository:

1. Run `claude setup-token` and save the token as the repository's Actions secret `CLAUDE_CODE_OAUTH_TOKEN`. The Claude GitHub app must be installed on the repository.
2. Add `.github/workflows/owner-review.yml` to the repository:

```yaml
name: Owner review
on:
  pull_request_review:
    types: [submitted]
  issue_comment:
    types: [created]
permissions:
  contents: write
  pull-requests: write
  issues: write
  id-token: write
jobs:
  owner-review:
    uses: faadiallop/foundations/.github/workflows/owner-review.yml@main
    with:
      prompt: |
        How to revise here, e.g. "Follow the 'Answering a review' section of CLAUDE.md."
    secrets:
      CLAUDE_CODE_OAUTH_TOKEN: ${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}
```

3. Write the repository's answering steps in its `CLAUDE.md`, and keep its scheduled task's prompt to drafting only.

## Building Mason's queue

[`.github/workflows/mason-build.yml`](.github/workflows/mason-build.yml) builds Mason's queue for any of the owner's repositories; [`.github/workflows/mason.yml`](.github/workflows/mason.yml) is this repository's own caller. A run starts on four events: `mason-ready` added to an issue, `mason-bench` taken off one, a start by hand, and a start signal from another repository, which is a start by hand that carries the issue that closed as the input `closed`. Every run begins with a gate, [`.github/scripts/mason_gate.py`](.github/scripts/mason_gate.py), a plain script with no agent. It starts a build only when the owner sent the event and only when there is work: a ticket that is unstarted with every blocker closed, or a blueprint whose tickets are all closed while its pull request is an open draft, or while it has none. An idle queue costs no usage. When work is ready and the secret `CLAUDE_CODE_OAUTH_TOKEN` is missing, the gate adds `mason-bench` to the blueprint's issue and sends the message that ends a build (below). It does the same, and looks for the next blueprint with work, where the blueprint has no line `Building cap: $N`, where its line `New cost:` is missing or names a cost the owner has not accepted, where any account but the owner's wrote it or edited it last, or where GitHub's answer names no such account, as when it is gone ([`.github/scripts/mason_cap.py`](.github/scripts/mason_cap.py)). Where GitHub gives no answer at all, it puts that one blueprint on the bench and looks no further. The message recommends a number, or says what else would mend it. A build that has not begun waits, with no label and no message, while its cap and what the builds of the last seven days used in the repository come to more than a week's limit together (`MOST_A_WEEK` in [`check_tickets.py`](plugins/mason/skills/mason/scripts/check_tickets.py)); a later start tries it again. Otherwise one lead agent runs on his Claude subscription with the Mason plugin loaded, with three hours as its limit, on the model named by the `Lead model:` line of Mason's build step (`sonnet` where there is none). A ticket whose first line is `Blueprint: owner/repo#N` belongs to a blueprint in another repo and counts as work while that blueprint is open and not on the bench; the repo's own blueprints come first. One build runs at a time in a repository, and none that waits is cancelled when another joins the queue. A build that has waited its turn first takes `mason-building` off any ticket that still carries it, since no lead is at work on it, then runs the gate again and builds only what is ready then. The scripts and the plugins come from one ref of `faadiallop/foundations`, `main` unless the caller names another. Before the agent starts, [`.github/scripts/mason_begin.py`](.github/scripts/mason_begin.py) begins the lead's record, a comment on the blueprint's issue, and works out what the lead may use: the building cap, less what every lead before it used, less $1. Claude Code stops the lead there. GitHub ends a sign-in after an hour, so a program beside the lead, [`.github/scripts/mason_signin.py`](.github/scripts/mason_signin.py), gets it a fresh one every 30 minutes, and git and the GitHub CLI use the newest by themselves; a call with a token of its own, such as the owner's, keeps it. A renewal that fails is tried again every 5 minutes. If none has worked ten minutes before the sign-in runs out, the program stops the lead, and the record says that it met an error. The last step on the build's machine cancels every sign-in still alive. When less than $2 is left, no lead starts. A lead that left no cost is counted at 16 cents a minute, never at more than its limit, and the record says that this is an estimate. A blueprint in another repository gives each lead its number less $1, since its leads have no record here. After the agent's step, however it ended (a green run included), a step with no agent runs [`.github/scripts/mason_stop.py`](.github/scripts/mason_stop.py), from the same checkout of foundations. It pushes what the builder of a ticket still building had committed, on the ticket's own branch, takes `mason-building` off, so that the ticket is unstarted again, and fills the record in: how the lead ended, its minutes, turns, cost and models, how many calls were refused, what it finished, and any push GitHub refused. The record holds nothing the lead said, and only a record the workflow wrote is counted ([`.github/scripts/mason_record.py`](.github/scripts/mason_record.py)). A run cancelled before its lead began leaves no record. Test the gate with `python3 -I -B -m unittest discover -s .github/scripts -p test_mason_gate.py`. Test the begin and stop scripts the same way with `-p test_mason_stop.py`, and the sign-in program with `-p test_mason_signin.py`.

A ticket may wait on an issue in another repository, named `owner/repo#N` under its "Blocked by". The gate counts such a blocker as closed when it can read it closed, or when the start signal's input names it. When a build ends, a job of its own with no agent, on another machine, runs [`.github/scripts/mason_end.py`](.github/scripts/mason_end.py). It works from GitHub and the lead's record alone, so it also runs when the build's machine is lost: it then puts back the ticket that lead had marked. If the blueprint still has work ready, it starts the workflow again, at most three times for one build, and not after a restart that finished nothing new (no ticket closed, no commit saved, no review, no pull request marked ready) or a build that someone cancelled, or one that reached its building cap, nor after a restart that failed before its lead began. Then it adds `mason-bench` to the blueprint's issue; taking the label off starts the build again with three restarts anew. At the building cap he changes the line first, and what was used before still counts. Work that waits on a ticket on the bench, on an open blocker or on his yes to the pull request causes neither a restart nor a bench. When no restart follows, however the build ended, the job sends one message ([`.github/scripts/mason_message.py`](.github/scripts/mason_message.py)), which names him: on the build's pull request, or on the blueprint's issue where there is none. Its first sentence says how the build ended; then come what is unfinished, what is done, the restarts used, what all its leads used beside the building cap, that he need do nothing where Mason's scheduled run will answer the stop, and what he can do. Where the message is on the pull request and the blueprint is on the bench, the lead's record says why too, or a short comment where no lead was started. In Claude Duet, the session that hands a build over opens its draft pull request first and follows it, so the merge or the message reaches him there. A blueprint in another repository has no record: its build is started again only while each lead closes a ticket here, and otherwise the next ready ticket goes on the bench. The script also starts the workflow if another blueprint has work ready, and sends a start signal to each repository named in a `Waited on by: owner/repo#N` comment on an issue the run closed. It sends both with the owner's token, the Actions secret `MASON_START_TOKEN` (a fine-grained token of the owner whose one permission is Actions, read and write, on the repositories and on `faadiallop/mason-test`, where the build's reviewer also uses it to start the paid checks). Each start is a workflow dispatch of `mason.yml` on the target's default branch, which the step reads from the API; the signal carries the closed issue as the input `closed`, and a restart carries the one its own run was started with, if any. A call to GitHub that gets no answer, a server error or a rate limit that asks for a pause is made again up to three times, after pauses of 2, 5 and 10 seconds; each try is ended after a minute without an answer, so a call that hangs each time is given up after a little over four minutes. A comment is looked for before it is made again, so none is made twice. Without the token no start is sent: the job comments on each such issue, and on the next blueprint that has work, naming him, and passes. A start GitHub refuses is tried three times; if it still fails, the job comments on the blueprint's issue that the next build was not started, naming him. A blueprint whose own restart could not be sent goes on the bench too. Test it with `-p test_mason_end.py`.

To use it in another repository, save the secret as for the owner review above and add `.github/workflows/mason.yml` (to build with another ref of foundations, say a branch to prove it before it merges, add `with: foundations_ref: <ref>` under `uses:`):

```yaml
name: Mason
on:
  issues:
    types: [labeled, unlabeled]
  workflow_dispatch:
    inputs:
      closed:
        description: The issue in another repo that closed (owner/repo#N), when a start signal sets it.
        required: false
        type: string
permissions:
  contents: write
  pull-requests: write
  issues: write
  id-token: write
jobs:
  mason:
    uses: faadiallop/foundations/.github/workflows/mason-build.yml@main
    secrets:
      CLAUDE_CODE_OAUTH_TOKEN: ${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}
      MASON_START_TOKEN: ${{ secrets.MASON_START_TOKEN }}
```

## Keeping the work going

A scheduled Claude task of the owner's runs Mason every few hours, by [`ideas.md`](plugins/mason/skills/mason/references/ideas.md). It reads his goals page for their order, sorts and ranks his ideas (the issues labelled `mason-idea`), answers the stops that his standing word covers, plans the next idea and hands it to the workflow above. Once a week it looks for new open-source projects and new ways of building with agents, and keeps what it finds in [`open-source-watch.md`](open-source-watch.md). Three scripts do the parts that need no judgement: [`next_work.py`](plugins/mason/skills/mason/scripts/next_work.py) lists what a run has to do, [`sort_idea.py`](plugins/mason/skills/mason/scripts/sort_idea.py) writes a verdict without touching his words, and [`new_projects.py`](plugins/mason/skills/mason/scripts/new_projects.py) searches GitHub and Hugging Face.

To set it up, make a scheduled task that needs no computer. Its prompt names the repositories to attach with push access, his GitHub login, the address of his goals page, the hour of the day's first run, and that file, to be followed for one run.

The task acts from the owner's own account, so what holds it is the scripts: no build starts with a new cost he has not accepted, and none begins on a blueprint of its own repository that would take the last seven days there past their limit. Two settings hold what no script here can see. GitHub's budget for Actions, at $0 with a stop, keeps builds in private repositories to the minutes his plan includes. Usage credits, switched off in Claude's settings, keep the work to his Claude plan.

## The weekly digest

[`.github/workflows/mason-digest.yml`](.github/workflows/mason-digest.yml) tells the owner each week what merged without his yes, in the repository that the merge rule counts as machinery in full. Its header says how it works. The caller, in `faadiallop/Apologetics-Bootcamp`, sets the schedule and the files to watch; started by hand it prints a digest and posts nothing, or, before a release, posts everything that changed since the last one. Test the script with `python3 -I -B -m unittest discover -s .github/scripts -p test_mason_digest.py`.

## How the references stay current

Two scheduled Claude tasks research authoritative sources (standards bodies and official documentation), update the reference files, and open a pull request here. Each merges by the merge rule in the `domain-principles` skill ("Who merges a change"): a reviewer who did not write it must have nothing left to mend, and doctrine waits for the owner. See [`CLAUDE.md`](CLAUDE.md) for the rules those tasks follow.
