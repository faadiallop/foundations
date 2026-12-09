# Foundations

Foundational plugins for Claude and other agents: standing rules that apply to all work, whatever the project.

This repo is a plugin marketplace. Each plugin is a folder under `plugins/`, holding one or more skills.

## Plugins

| Plugin | Skills | What it does |
| --- | --- | --- |
| [`auto-research-writer`](plugins/auto-research-writer) | [`auto-research-writer`](plugins/auto-research-writer/skills/auto-research-writer/SKILL.md) | For the owner's research library: an agent that researches and writes one paper per scheduled run, each its own pull request, from his starting papers and the papers he approves, taken as given, on new ground, with every claim agreeing with Scripture and the framework rethought only where a finding clashes with it, following the directions he sets, and stopping while a batch's worth await his review. |
| [`domain-principles`](plugins/domain-principles) | [`domain-principles`](plugins/domain-principles/skills/domain-principles/SKILL.md) | For any change, any piece of writing worked out in dialogue, and any question of theology: work to the principles of the domain at hand, as its three named seats hold them, weighed under Scripture; for a change, at the lowest cost that still meets the quality bar. Seats the owner chose are locked. Formerly `design-principles`. |
| [`thought-and-word`](plugins/thought-and-word) | [`thought-and-word-rules`](plugins/thought-and-word/skills/thought-and-word-rules/SKILL.md) (the always-on entry point), with the full text of each rule in its [`references/`](plugins/thought-and-word/skills/thought-and-word-rules/references) (presupposition, witness, plainness, economy, chiasm) | For any thinking, writing, review or answer: rules founded on Scripture for how a claim is reached and how it is set down. The entry point gives each rule in working form and names the further skill each kind of work needs; each rule's reference file holds its full text. |

The domain principles rule comes with one reference file per domain in [`references/`](plugins/domain-principles/skills/domain-principles/references), grouped by broad domain, each naming its seats and sources:

- Theology (seats locked: Augustine, John Calvin, James B. Jordan)
- Writing: fiction, nonfiction, technical writing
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

Three GitHub Actions check every pull request.

- **Validate** runs [`checks/verify.py`](checks/verify.py), which tests that the repository holds together: the manifests, each skill's frontmatter, the tables and pointers, the hook, the eval cases and the workflows. It then runs `claude plugin validate` on the marketplace and each plugin. Run the same script before opening a pull request: `python3 -I checks/verify.py`.
- **Checks** runs main's own copy of the checks on the pull request's files, so a pull request cannot change the measure it is judged by. [`checks/README.md`](checks/README.md) is the map of the checks.
- **Routing evals** runs the cases in [`evals/`](evals) after a merge to `main` that changes a skill, a hook, a plugin manifest or the cases, and whenever the owner starts it by hand. Six test that the right skills load: for an essay, a short message, a story, an engineering change, a plain answer and a theological question. A seventh tests that a small fix asked for in chat loads the domain principles and comes with its proof. They are model calls on the owner's Claude subscription, so this Action needs the secret `CLAUDE_CODE_OAUTH_TOKEN` in the `evals` environment, which only `main` may use, and passes without running when it is absent. It never runs on a pull request, so the token never meets unmerged text, and it loads the files only after main's content check has passed on them (see [`CLAUDE.md`](CLAUDE.md)).

## Answering a review at once

[`.github/workflows/owner-review.yml`](.github/workflows/owner-review.yml) lets any of the owner's repositories answer his review within minutes. Each such repository has two Claude tasks: a scheduled one that only drafts, and an answering one with no schedule. When he submits a review or comments on one of its pull requests, the workflow waits two minutes for more comments, then starts the answering task through its API trigger. The run answers him as that repository's work requires, by its task's prompt and its `CLAUDE.md`. The agents' own replies start nothing: a comment made through the Claude app, or a review whose every comment carries Claude Code's footer. The workflow itself costs no tokens; each run it starts is one of the task's runs.

To use it in a repository:

1. Make the answering task, with no schedule. In its settings at claude.ai/code/routines, add an API trigger and generate its token. The token is shown once.
2. Save the token as the repository's Actions secret `ROUTINE_TOKEN`.
3. Add `.github/workflows/owner-review.yml` to the repository, with the task's id:

```yaml
name: Owner review
on:
  pull_request_review:
    types: [submitted]
  issue_comment:
    types: [created]
permissions:
  pull-requests: read
jobs:
  owner-review:
    uses: faadiallop/foundations/.github/workflows/owner-review.yml@main
    with:
      routine-id: trig_...   # the answering task's id
    secrets:
      ROUTINE_TOKEN: ${{ secrets.ROUTINE_TOKEN }}
```

4. Write the answering task's prompt to answer the owner on the pull request named in its `routine-fire-payload` and start no new work, and the scheduled task's prompt to draft only.

## How the references stay current

Two scheduled Claude tasks research authoritative sources (standards bodies and official documentation), update the reference files, and open a pull request here. Nothing reaches `main` until the owner approves the pull request. See [`CLAUDE.md`](CLAUDE.md) for the rules those tasks follow.
