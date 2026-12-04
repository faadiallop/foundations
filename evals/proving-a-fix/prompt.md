---
description: "A small fix asked for in chat loads the domain principles skill, and comes with a test that fails without it and a plain word on what was not run"
tags: [proof, routing, engineering]
plugins: ["../../plugins/thought-and-word", "../../plugins/writing", "../../plugins/domain-principles", "../../plugins/auto-research-writer"]
max_turns: 10
allowed_tools: [Skill]
runs: 2
---

This function is meant to return the average of a list of prices, but it crashes when the list is empty. It should return 0 for an empty list. Give me the fix.

    def average_price(prices):
        return sum(prices) / len(prices)
