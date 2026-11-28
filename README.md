# Foundations

Foundational plugins for Claude and other agents: standing rules that apply to all work, whatever the project.

This repo is a plugin marketplace. Each plugin is a folder under `plugins/`, holding one or more skills.

## Plugins

| Plugin | Skills | What it does |
| --- | --- | --- |
| [`design-principles`](plugins/design-principles) | [`design-principles-rule`](plugins/design-principles/skills/design-principles-rule/SKILL.md) | For any change: apply the best design principles of the domain at hand, at the lowest cost that still meets the quality bar. |
| [`thought-and-word`](plugins/thought-and-word) | [`thought-and-word-rules`](plugins/thought-and-word/skills/thought-and-word-rules/SKILL.md) (the index), [`presupposition-rule`](plugins/thought-and-word/skills/presupposition-rule/SKILL.md), [`witness-rule`](plugins/thought-and-word/skills/witness-rule/SKILL.md), [`teachers-rule`](plugins/thought-and-word/skills/teachers-rule/SKILL.md), [`plainness-rule`](plugins/thought-and-word/skills/plainness-rule/SKILL.md), [`economy-rule`](plugins/thought-and-word/skills/economy-rule/SKILL.md), [`chiasm-rule`](plugins/thought-and-word/skills/chiasm-rule/SKILL.md) | For any thinking, writing, review or answer: rules founded on Scripture for how a claim is reached and how it is set down. The index gives each rule in working form; each rule's own skill holds its full text. |
| [`writing-dialogue`](plugins/writing-dialogue) | [`writing-dialogue`](plugins/writing-dialogue/skills/writing-dialogue/SKILL.md) | For an essay, research paper or other piece of writing: work out the ideas in dialogue, then draft the whole and edit it together. |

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
/plugin install writing-dialogue@foundations
```

A plugin installed this way stays on that machine. A cloud session starts from a fresh copy of a repo and brings none of the machine's plugins or settings with it, so use the account route for cloud sessions.

**Making the rules always apply.** A skill loads when its description matches the task, which is usual but not certain. Where a plugin is loaded in Claude Code, a session-start hook also notes that its rule is in force; hooks do not run in chat or on a phone, so there the account's own instructions for Claude should name the rules. Subagents that start fresh see only their brief, so the rules tell agents to pass them on. To make every agent that works in a repo apply the design principles rule every time (cloud sessions and CI included), add this to the repo's `CLAUDE.md` or `AGENTS.md`:

```markdown
## Foundations

Before making any change here, read and apply
https://github.com/faadiallop/foundations/blob/main/plugins/design-principles/skills/design-principles-rule/SKILL.md
and the reference file it names for the domain of the change.
When you hand work to a subagent, say in the brief that this rule applies.
```

**Any other agent.** Point it at the `SKILL.md` files. The skills and their references are plain Markdown.

## How the references stay current

Two scheduled Claude tasks research authoritative sources (standards bodies and official documentation), update the reference files, and open a pull request here. Nothing reaches `main` without the pull request being merged. See [`CLAUDE.md`](CLAUDE.md) for the rules those tasks follow.
