# Design Principles Rule

A standing rule for Claude and other agents: **apply the best design principles of the domain at hand, at the lowest cost that still meets the quality bar.**

The rule is a skill, [`skills/design-principles-rule/SKILL.md`](skills/design-principles-rule/SKILL.md). It comes with one reference file per domain in [`references/`](skills/design-principles-rule/references), each listing current principles with their sources:

- CI/CD and DevOps, UI/UX, architecture and code, APIs, databases, security, cloud, technical writing (refreshed monthly)
- AI: skills, plugins, agents, MCP, prompting, hooks and settings, Claude API applications (refreshed weekly)

## Using it

**Claude Code (any machine, cloud sessions included).** Install the plugin:

```
/plugin marketplace add faadiallop/design-principles-rule
/plugin install design-principles-rule@design-principles-rule
```

**A single repository.** To make every agent that works in a repo apply the rule, including cloud sessions and CI, add this to the repo's `CLAUDE.md` (or `AGENTS.md`):

```markdown
## Design principles

Before designing, building or reviewing anything here, read and apply
https://github.com/faadiallop/design-principles-rule/blob/main/skills/design-principles-rule/SKILL.md
and the reference file it names for the domain of the task.
```

**Claude chat, Cowork and phone.** Add `skills/design-principles-rule` as a saved skill in Claude's settings, or install this repo as a plugin there.

**Any other agent.** Point it at the `SKILL.md` above. The rule and its references are plain Markdown.

## How the references stay current

Two scheduled Claude tasks research authoritative sources (standards bodies and official documentation), update the reference files, and open a pull request here. Nothing reaches `main` without the pull request being merged. See [`CLAUDE.md`](CLAUDE.md) for the rules those tasks follow.
