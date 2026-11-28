# Foundations

Foundational skills for Claude and other agents: standing rules that apply to all work, whatever the project.

## Skills

| Skill | What it does |
| --- | --- |
| [`design-principles-rule`](skills/design-principles-rule/SKILL.md) | For any change: apply the best design principles of the domain at hand, at the lowest cost that still meets the quality bar. |

The design principles rule comes with one reference file per domain in [`references/`](skills/design-principles-rule/references), each listing current principles with their sources:

- CI/CD and DevOps, UI/UX, architecture and code, APIs, databases, security, cloud, technical writing (refreshed monthly)
- AI: skills, plugins, agents, MCP, prompting, hooks and settings, Claude API applications (refreshed weekly)

## Using it

**Claude Code (any machine, cloud sessions included).** Install the plugin:

```
/plugin marketplace add faadiallop/foundations
/plugin install foundations@foundations
```

**A single repository.** A skill loads when its description matches the task. To make the rules apply always, for every agent that works in a repo (cloud sessions and CI included), add this to the repo's `CLAUDE.md` or `AGENTS.md`:

```markdown
## Foundations

Before making any change here, read and apply
https://github.com/faadiallop/foundations/blob/main/skills/design-principles-rule/SKILL.md
and the reference file it names for the domain of the change.
```

**Claude chat, Cowork and phone.** Add each folder under `skills/` as a saved skill in Claude's settings, or install this repo as a plugin there.

**Any other agent.** Point it at the `SKILL.md` files. The skills and their references are plain Markdown.

## How the references stay current

Two scheduled Claude tasks research authoritative sources (standards bodies and official documentation), update the reference files, and open a pull request here. Nothing reaches `main` without the pull request being merged. See [`CLAUDE.md`](CLAUDE.md) for the rules those tasks follow.
