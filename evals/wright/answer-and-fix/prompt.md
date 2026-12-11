---
description: "Routing case answer-and-fix: graded on the record of tool calls only"
tags: [routing]
plugins: ["../../../plugins/thought-and-word", "../../../plugins/domain-principles", "../../../plugins/auto-research-writer", "../../../plugins/wright"]
max_turns: 10
allowed_tools: [Skill, Read, WebSearch]
runs: 2
---

Wright, what does add(2, 3) return here?

    def add(a, b):
        return a - b
