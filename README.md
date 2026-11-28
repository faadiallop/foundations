# Foundations

Foundational plugins for Claude and other agents: standing rules that apply to all work, whatever the project.

This repo is a plugin marketplace. Each plugin is a folder under `plugins/`, holding one or more skills.

## Plugins

| Plugin | Skills | What it does |
| --- | --- | --- |
| [`design-principles`](plugins/design-principles) | [`design-principles-rule`](plugins/design-principles/skills/design-principles-rule/SKILL.md) | For any change: apply the best design principles of the domain at hand, at the lowest cost that still meets the quality bar. |
| [`thought-and-word`](plugins/thought-and-word) | [`thought-and-word-rules`](plugins/thought-and-word/skills/thought-and-word-rules/SKILL.md) (the always-on entry point), with the full text of each rule in its [`references/`](plugins/thought-and-word/skills/thought-and-word-rules/references) (presupposition, witness, plainness, economy, chiasm) | For any thinking, writing, review or answer: rules founded on Scripture for how a claim is reached and how it is set down. The entry point gives each rule in working form and names the further skill each kind of work needs; each rule's reference file holds its full text. |
| [`writing`](plugins/writing) | [`writing`](plugins/writing/skills/writing/SKILL.md) | For every piece of writing, long or short, fiction or not: work out the ideas in dialogue, then draft the whole and edit it together; write a short piece straight through. Holds the [teachers rule](plugins/writing/skills/writing/references/teachers.md): the user's teachers for each subject. |

The design principles rule comes with one reference file per domain in [`references/`](plugins/design-principles/skills/design-principles-rule/references), each listing current principles with their sources:

- CI/CD and DevOps, UI/UX, architecture and code, APIs, databases, security, cloud, technical writing (refreshed monthly)
- AI: skills, plugins, agents, MCP, prompting, hooks and settings, Claude API applications (refreshed weekly)

## Using it

**Through a Claude account (chat, desktop and cloud sessions).** This is the way that reaches every place Claude runs. In Claude, open Customize > Plugins > Add marketplace, give `faadiallop/foundations`, turn on "Sync automatically", and enable the plugins you want. Plugins enabled on the account load wherever that account is signed in, and follow this repo as it changes.

**Claude Code on one machine.** Add the marketplace once, then install the plugins you want:

```
/plugin marketplace add faadiallop/foundations
/plugin install design-principles@foundations
/plugin install thought-and-word@foundations
/plugin install writing@foundations
```

A plugin installed this way stays on that machine. A cloud session starts from a fresh copy of a repo and brings none of the machine's plugins or settings with it, so use the account route for cloud sessions.

**Making the rules always apply.** One skill is the entry point: `thought-and-word-rules`. It holds the rules that apply to all work, and a table near its top names the further skill each kind of work needs (`writing` for a piece of writing, `design-principles-rule` for a change). So only that one skill has to be made always-on, and a new kind of work needs only a new row in its table.

A skill loads when its description matches the task, which is usual but not certain. So:

- In Claude Code, the `thought-and-word` plugin's session-start hook notes that the entry point is in force.
- Hooks do not run in chat or on a phone, so there the account's own instructions for Claude should say: "Always apply my thought-and-word-rules skill."
- A subagent starts with only its brief. So the entry point tells agents to name the skills in the brief of a subagent whose work reaches the user as it stands (it edits files, decides, or writes for the user), and to leave them out of one that only searches or reads, whose findings come back to be used under the rules.
- To make every agent that works in a repo apply the rules every time (cloud sessions and CI included), add this to the repo's `CLAUDE.md` or `AGENTS.md`:

```markdown
## Foundations

Before any work here, read and apply
https://github.com/faadiallop/foundations/blob/main/plugins/thought-and-word/skills/thought-and-word-rules/SKILL.md
and the further skill it names for the kind of work.
When you hand a subagent work that edits files, makes decisions or writes for the user,
say in the brief that these skills apply. A subagent that only searches or reads doesn't need them.
```

**Any other agent.** Point it at the `SKILL.md` files. The skills and their references are plain Markdown.

## How changes are checked

A GitHub Action validates every pull request: the marketplace, each plugin, and each skill's frontmatter. The cases in [`evals/`](evals) test that the right skills load for an essay, a short message, a story, an engineering change, a plain answer and a theological question; a second Action runs them on any pull request that changes a skill, a hook, a plugin manifest or the cases. They are model calls on the owner's Claude subscription, so that Action needs the repository secret `CLAUDE_CODE_OAUTH_TOKEN` and passes without running when it is absent (see [`CLAUDE.md`](CLAUDE.md)).

## How the references stay current

Two scheduled Claude tasks research authoritative sources (standards bodies and official documentation), update the reference files, and open a pull request here. Nothing reaches `main` without the pull request being merged. See [`CLAUDE.md`](CLAUDE.md) for the rules those tasks follow.
