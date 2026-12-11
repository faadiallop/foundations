---
description: "Routing case small-task: graded on the record of tool calls only"
tags: [routing]
plugins: ["../../../plugins/thought-and-word", "../../../plugins/domain-principles", "../../../plugins/auto-research-writer", "../../../plugins/wright"]
max_turns: 10
allowed_tools: [Skill, WebSearch, "Read(plugins/**)"]
runs: 2
---

Wright, count the plugins in the foundations repo and tell me the number. Change nothing.
