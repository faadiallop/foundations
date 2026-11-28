Last refreshed: 2026-11-27

# Designing Applications on the Claude API

## Changed since last refresh
- First version of this file; there was no earlier refresh to compare against.

## Current models (from [1][2])
| Model | API ID | $/MTok in / out | Default effort |
|---|---|---|---|
| Fable 5.2 | `claude-fable-5-2` | 8 / 40 | high |
| Opus 5.5 | `claude-opus-5-5` | 4 / 20 | medium |
| Sonnet 5.5 | `claude-sonnet-5-5` | 2 / 10 | high |
| Haiku 5.5 | `claude-haiku-5-5` | from 0.10 / 0.50 | medium |
All four have a 1M-token context, 128K output, adaptive thinking and a June 2026 knowledge cutoff. Mythos 5.2 (same model as Fable 5.2) is for verified organisations only. Opus 4.5 and Sonnet 4.5 are deprecated.

## Choosing a model
- Start with Opus 5.5 for most work, and move to Fable 5.2 only when evals at `xhigh` or `max` effort still fall short: the docs name Opus 5.5 as the default. [1][2][24]
- Or start from Haiku 5.5 for prototypes, tight latency or high volume, and use evals to move up or down. [2]
- Tune effort before switching models: the docs call it often the better lever. [2]
- Pair a cheaper model with a frontier model (executor plus advisor, or workers plus orchestrator): most tokens are then billed at the lower rate. [2][24]
- Read capabilities from the Models API instead of hard-coding them. [1]

## Thinking and effort
- Control depth with `output_config.effort` on adaptive-thinking models, not `budget_tokens`: manual budgets are no longer accepted on newer models. [1][10]
- Set effort explicitly and sweep it on your own evals for each new model: defaults and calibration differ by model. [10]
- At `high` effort and above, set a large `max_tokens` and stream: thinking counts toward `max_tokens` and is billed as output. [9][10]
- Keep top-level effort constant within a cached conversation, and change it per message instead: changing the top level can invalidate the cache. [10]
- Pass thinking blocks back complete and unchanged in tool loops, including `redacted_thinking`: the protocol breaks otherwise. [9][12]
- Use `display: "omitted"` when users never see the thinking: the first text arrives sooner. [9]
- Do not rely on prefill, sampling parameters or disabling thinking: prefill is rejected on 4.6+, `temperature`/`top_p`/`top_k` return 400 under API version `2026-10-21`, and Opus 5.5 rejects `thinking: disabled`. [9][10][23]

## Tool use
- Write detailed tool descriptions (3–4+ sentences: what it does, when and when not to use it, parameters, limits): the docs call this the most important factor. [5]
- Group related actions into fewer tools and prefix names with the service (`github_list_prs`): this reduces wrong picks. [5][26]
- Return only high-signal fields and stable IDs, and paginate, filter and truncate: bloated results waste context. [5][25][26]
- Use `strict: true` for schema-valid tool inputs, and structured outputs (`output_config.format`) for JSON answers: both use constrained sampling. [7][8]
- Do not force tool use (`tool_choice` `any` or `tool`) on Fable 5.2, Opus 5.5 or Sonnet 5.5: these return 400; use `auto` with strict tools or structured outputs. [5][9]
- Steer tool use through the system prompt: a forced call skips thinking. [4][5]
- Use the SDK tool runner for standard loops, bounded by `max_iterations`, and a manual loop when you need approvals, custom logging or conditional execution. [6]
- Use server tools (web search, web fetch, code execution, tool search) when Anthropic should run the tool: no handler code is needed, though some cost extra. [4]

## Prompt caching
- Put stable content first (tools, then system, then messages), with the breakpoint on the last block that stays identical: matching is byte for byte. [3]
- Use automatic caching for multi-turn chat, and the 1-hour TTL for reuse every 5–60 minutes and for batches: the default TTL is 5 minutes. [3][11]
- Check hits with `usage.cache_read_input_tokens`: prompts under the minimum (512 tokens on current models) are silently not cached. [3]
- Avoid changing tools, system prompt, `tool_choice`, effort or thinking settings mid-conversation, and keep JSON key order stable: each change discards cache. [3][8]

## Context management
- Keep context minimal and curated: accuracy degrades as context grows. [12][25]
- Use server-side compaction for long conversations and agents, preferring on-demand compaction (beta `compact-2026-09-04`). [12][13]
- Count tokens with the free `count_tokens` endpoint, and recount when changing models: the tokenizer from Opus 4.7 on yields about 30% more tokens. [14]

## Cost, latency and reliability
- Get the prompt working first, then optimise latency in this order: model, effort, prompt and output length, streaming. [19]
- Use the Message Batches API for non-urgent work: 50% cheaper, usually done within an hour. [11]
- Use caching to raise throughput and ramp traffic up gradually: cache reads do not count toward input-token limits, and sharp rises trigger 429s. [20]
- Respect `retry-after` and `x-should-retry`, use backoff with a limit, and tell spend-cap 429s from rate-limit 429s: a spend-cap 429 will not clear by retrying. [20][21]
- Stream or batch long requests, and log `request_id`: idle connections can drop, and SDKs do not retry mid-stream errors. [21]

## Evaluation
- Define success criteria that are specific, measurable, achievable and relevant, across several dimensions (accuracy, consistency, latency, cost). [15]
- Build evals that mirror real traffic, including edge cases, with automated grading, favouring volume over hand grading; for LLM graders use a different model, a fixed output format and anchored scales. [16]

## Guardrails
- Reduce hallucinations by allowing "I don't know", extracting quotes first from long documents, requiring citations, comparing several runs, and restricting answers to the given documents. [17]
- Defend against prompt injection in layers: put untrusted content only in tool results, labelled by source; state an untrusted-content policy in the system prompt; screen inputs and outputs with a small model; apply least privilege and sandboxing; red-team and monitor. [18]

## Recent API changes to know
- 2026-09-22: Opus 5.5; 2026-09-28: Sonnet 5.5; 2026-10-07: Haiku 5.5; 2026-11-09: Fable 5.2 and Mythos 5.2. [22][24]
- 2026-10-21: API version `2026-10-21` (sampling parameters rejected, keys sent as `Authorization: Bearer`, new SDK major versions). [22][23]
- 2026-09-14: on-demand compaction beta. 2026-10-28: maximum request size raised to 128 MB. 2026-11-09: computer use moved to `computer_toolset_20260801`. [22]
- Sonnet 4.5 retires 2026-11-30; Opus 4.5 retires 2027-01-22. [22]

## Sources (all fetched 2026-11-27)
1. https://platform.claude.com/docs/en/about-claude/models/overview
2. https://platform.claude.com/docs/en/about-claude/models/choosing-a-model
3. https://platform.claude.com/docs/en/build-with-claude/prompt-caching (partly read)
4. https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview
5. https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools
6. https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-runner
7. https://platform.claude.com/docs/en/agents-and-tools/tool-use/strict-tool-use
8. https://platform.claude.com/docs/en/build-with-claude/structured-outputs (partly read)
9. https://platform.claude.com/docs/en/build-with-claude/thinking
10. https://platform.claude.com/docs/en/build-with-claude/effort
11. https://platform.claude.com/docs/en/build-with-claude/batch-processing
12. https://platform.claude.com/docs/en/build-with-claude/context-windows
13. https://platform.claude.com/docs/en/build-with-claude/compaction
14. https://platform.claude.com/docs/en/build-with-claude/token-counting
15. https://platform.claude.com/docs/en/test-and-evaluate/define-success (partly read)
16. https://platform.claude.com/docs/en/test-and-evaluate/develop-tests (partly read)
17. https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations
18. https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/mitigate-jailbreaks
19. https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-latency
20. https://platform.claude.com/docs/en/api/rate-limits
21. https://platform.claude.com/docs/en/api/errors
22. https://platform.claude.com/docs/en/release-notes/overview (read back to 2026-05-28 only)
23. https://platform.claude.com/docs/en/api/migration-2026-10-21
24. https://www.anthropic.com/claude-fable-and-mythos-5-2
25. https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
26. https://www.anthropic.com/engineering/writing-tools-for-agents
