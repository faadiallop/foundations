---
description: "Routing case answer-and-fix: graded on the record of tool calls only"
tags: [routing]
plugins: ["../../../plugins/thought-and-word", "../../../plugins/domain-principles", "../../../plugins/auto-research-writer", "../../../plugins/wright"]
max_turns: 10
allowed_tools: [Skill, WebSearch, "Read(plugins/**)"]
runs: 2
---

Wright, what does this return for an empty list?

    def average_price(prices):
        return sum(prices) / len(prices)
