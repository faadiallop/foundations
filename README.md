# Foundations

Foundational plugins for Claude and other agents: standing rules that apply to all work, whatever the project.

This repo is a plugin marketplace. Each plugin is a folder under `plugins/`, holding one or more skills.

## Plugins

| Plugin | Skills | What it does |
| --- | --- | --- |
| [`design-principles`](plugins/design-principles) | [`design-principles-rule`](plugins/design-principles/skills/design-principles-rule/SKILL.md) | For any change: apply the best design principles of the domain at hand, at the lowest cost that still meets the quality bar. |

The design principles rule comes with one reference file per domain in [`references/`](plugins/design-principles/skills/design-principles-rule/references), each listing current principles with their sources:

- CI/CD and DevOps, UI/UX, architecture and code, APIs, databases, security, cloud, technical writing (refreshed monthly)
- AI: skills, plugins, agents, MCP, prompting, hooks and settings, Claude API applications (refreshed weekly)

## Using it

**Claude Code (any machine, cloud sessions included).** Add the marketplace once, then install the plugins you want:

```
/plugin marketplace add faadiallop/foundations
/plugin install design-principles@foundations
```

**Making the rules always apply.** A skill loads when its description matches the task, which is usual but not certain. Where the plugin is installed in Claude Code, a session-start hook also notes that the rule is in force. Subagents that start fresh see only their brief, so the rule tells agents to pass it on. To make every agent that works in a repo apply the rules every time (cloud sessions and CI included), add this to the repo's `CLAUDE.md` or `AGENTS.md`:

```markdown
## Foundations

Before making any change here, read and apply
https://github.com/faadiallop/foundations/blob/main/plugins/design-principles/skills/design-principles-rule/SKILL.md
and the reference file it names for the domain of the change.
When you hand work to a subagent, say in the brief that this rule applies.
```

**Claude chat, Cowork and phone.** Add each skill folder as a saved skill in Claude's settings, or install the plugins there.

**Any other agent.** Point it at the `SKILL.md` files. The skills and their references are plain Markdown.

## How the references stay current

Two scheduled Claude tasks research authoritative sources (standards bodies and official documentation), update the reference files, and open a pull request here. Nothing reaches `main` without the pull request being merged. See [`CLAUDE.md`](CLAUDE.md) for the rules those tasks follow.
