# Miniature repository

A small tree shaped like the real one, for the fixtures of the verify script. The script must find nothing wrong with it. Each case in the list beside this folder changes it so that one check fails.

| Plugin | Skills | What it does |
| --- | --- | --- |
| [`design-principles`](plugins/design-principles) | [`design-principles-rule`](plugins/design-principles/skills/design-principles-rule/SKILL.md) | Design principles. |
| [`thought-and-word`](plugins/thought-and-word) | [`thought-and-word-rules`](plugins/thought-and-word/skills/thought-and-word-rules/SKILL.md) | The entry point. |
| [`writing`](plugins/writing) | [`writing`](plugins/writing/skills/writing/SKILL.md) | Writing. |

The marketplace is `.claude-plugin/marketplace.json`. Another repository points at the entry point by its web address:

```
https://github.com/example/miniature/blob/main/plugins/thought-and-word/skills/thought-and-word-rules/SKILL.md
```
