---
description: "Routing case small-fix: graded on the record of tool calls only"
tags: [routing]
plugins: ["../../../plugins/thought-and-word", "../../../plugins/domain-principles", "../../../plugins/auto-research-writer", "../../../plugins/wright"]
max_turns: 10
allowed_tools: [Skill, WebSearch, "Read(plugins/**)"]
runs: 2
---

Wright, this function should return 0 for an empty list, but it crashes. Fix it.

    def average_price(prices):
        return sum(prices) / len(prices)
