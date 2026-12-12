Last refreshed: 2026-12-12

Seats: Anthropic; OpenAI; Eugene Yan

# Designing Applications on the Claude API

Scope: applications that call a language model through an API, built on Claude: choosing the model, building and evaluating the application, thinking and effort, tools, caching, context, cost, latency, reliability and guardrails. Scale it to the application: a small internal tool needs a few dozen labelled cases, caching, a spend limit and bounded retries, not a fleet of graders or fine-tuning. Each point ends with who holds it: two or more seats make a rule; one witness is marked; a fact about the Claude platform comes from Anthropic's own documents and is marked (platform: Anthropic). The seats are Anthropic (its Claude API docs and engineering posts), OpenAI (its API guides on production, evals, cost and latency) and Eugene Yan (his writing on LLM systems and evals from 2023 to 2025). Agents and tool design: see `agent-design.md`; prompts: see `prompting.md`.

## Current models
- Claude Fable 5.2 (`claude-fable-5-2`): $8 in and $40 out per million tokens, default effort `high`, for demanding reasoning and long-horizon agentic work (Claude Mythos 5.2 is the same model, for verified organisations only); Claude Opus 5.5 (`claude-opus-5-5`): $4 and $20, default effort `medium`, for long-running agentic coding and knowledge work. Reason: price and role set the choice. (platform: Anthropic)
- Claude Sonnet 5.5 (`claude-sonnet-5-5`): $2 and $10, default effort `high`, for well-scoped coding, agent and enterprise work at speed; Claude Haiku 5.5 (`claude-haiku-5-5`): $0.10 and $0.50 for prompts up to 100,000 tokens ($0.50 and $2.50 above), default effort `medium`, the fastest, for classification, extraction, routing and subagent work at volume. Reason: as above. (platform: Anthropic)
- All four take text and images and have a 1M-token context, 128K output, adaptive thinking and a June 2026 knowledge cutoff; none retires before September to November 2027. Reason: limits a design must fit. (platform: Anthropic)
- Cache reads cost 0.025x the input price on Fable 5.2, 0.05x on Opus 5.5 and Sonnet 5.5, and 0.1x on other models; a 5-minute cache write costs 1.25x and a 1-hour write 2x; the Batch API takes 50% off, and the discounts stack; fast mode gives up to 2.5x output speed at twice the price on Fable 5.2 and Opus 5.5, not with the Batch API. Reason: these multipliers decide most of the bill. (platform: Anthropic)
- Opus 5, Opus 4.8 to 4.6, Sonnet 5, Sonnet 4.6 and Haiku 4.5 are still active; Opus 4.5 is deprecated and retires on 2027-01-22 (replacement Opus 5.5); Sonnet 4.5 retired on 2026-11-30. Reason: requests to a retired model fail. (platform: Anthropic)
- Read limits and capabilities from the Models API instead of hard-coding them. Reason: they differ by model and change. (platform: Anthropic)

## Choosing a model
- Choose and change models by an eval set built from your own prompts and data, not by public benchmarks or habit, and run it again on each new model. Reason: only your own cases show which model meets your bar. (Anthropic, OpenAI, Eugene Yan)
- Get the task working at full quality first, then try lower effort and smaller models on the same eval, and keep the cheapest that still passes. Reason: cutting cost first hides what good output looks like. (Anthropic, OpenAI)
- On Claude, start with Opus 5.5 at its default effort, and move to Fable 5.2 only when evals on Opus 5.5 at `xhigh` or `max` still fall short; start from Haiku 5.5 for prototypes and high-volume work with checkable outputs. Reason: these are the docs' stated starting points. (platform: Anthropic)
- Give frequent, bounded tasks the smallest model that passes, and send only the hard steps to a stronger one (on Claude, an executor that consults an advisor, or an orchestrator with cheaper workers). Reason: most tokens are then billed at the lower rate. (Anthropic, OpenAI)
- Try two or three effort settings on the eval before switching models. Reason: effort trades quality against cost and latency within one model, and is the cheaper change. (Anthropic, OpenAI)
- Compare models on cost per completed task, and price the hardest tenth of the work, not the median. Reason: a failed task still bills its tokens, then the retry. (one witness: Anthropic)

## Building the application
- Use the simplest design that meets the bar, and add retrieval, extra steps, fine-tuning or more agents only when evals show the need. Reason: each addition costs latency, money and upkeep. (Anthropic, OpenAI)
- Set the accuracy target from what a failure costs and what is realistically reachable (prior results, human performance), not from perfection. Reason: an unreachable target stalls the work. (Anthropic, OpenAI, Eugene Yan)
- Add retrieval when the model lacks knowledge (new, private or changing facts), and examples or fine-tuning when its behaviour is inconsistent. Reason: each lever fixes a different failure. (OpenAI, Eugene Yan)
- Give the model a few good examples of the task and its output. Reason: examples steer format and quality more reliably than description alone. (OpenAI, Eugene Yan)
- Split a catch-all prompt into single-purpose steps where one prompt does several jobs badly, and route the easy steps to a smaller model. Reason: each step is easier to get right, test and price. (Anthropic, OpenAI, Eugene Yan)

## Evaluation
- Build evals before the feature and run them on every change. Reason: without them every change is a guess. (Anthropic, OpenAI, Eugene Yan)
- Write success criteria that are specific and measurable, across several dimensions (accuracy, consistency, latency, cost). Reason: "good" cannot be tested. (Anthropic, OpenAI)
- Make the eval set mirror production traffic, with edge and adversarial cases, and keep adding real samples from logs. Reason: a set unlike the traffic passes a product that fails users. (Anthropic, OpenAI, Eugene Yan)
- Grade automatically where you can, favouring many cases over few hand-graded ones. Reason: volume catches what a small set misses. (Anthropic, OpenAI)
- Read the outputs, name the failure modes, form a hypothesis, and test each change against a baseline. Reason: a score alone does not say why the system fails. (OpenAI, Eugene Yan)
- Label pass or fail for objective criteria and win, lose or tie for subjective ones (see Rulings). Reason: binary labels give consistent annotators and graders that can be aligned. (OpenAI, Eugene Yan)
- Before trusting a model grader, measure its agreement with human labels on a held-out set, and keep people sampling production output after. Reason: an unaligned grader measures the wrong thing at scale. (Anthropic, OpenAI, Eugene Yan)
- Grade with a different model from the one that wrote the output. Reason: models favour their own answers. (Anthropic, Eugene Yan)
- In pairwise grading, run each pair in both orders and control for length. Reason: model graders favour the first position and longer answers. (OpenAI, Eugene Yan)

## Thinking and effort
- Set depth with `output_config.effort`; `budget_tokens` returns a 400 error on current models. Reason: manual thinking budgets are no longer accepted. (platform: Anthropic)
- Sweep effort on your own evals for each new model rather than carrying a setting over. Reason: each model's levels are calibrated differently. (platform: Anthropic)
- Set `max_tokens` large (64,000 for agentic work), stream large responses, and treat `stop_reason: max_tokens` as a failure. Reason: thinking counts toward `max_tokens` and bills as output. (platform: Anthropic)
- In a cached conversation, change effort per message and keep the top-level value constant. Reason: a top-level change rewrites the cached prefix. (platform: Anthropic)
- Pass thinking blocks back complete and unchanged, and do not edit the system prompt, tools or earlier tool results mid-conversation on Fable 5.2 or Opus 5.5. Reason: the prefix check rejects such requests with a 400 error. (platform: Anthropic)
- Thinking text is omitted by default on Claude 5 and later models; ask for `display: "summarized"` only where users see the thinking. Reason: omitted thinking lets the answer start sooner. (platform: Anthropic)
- Do not prefill the assistant turn or send `temperature`, `top_p` or `top_k`; Fable 5.2, Opus 5.5 and Sonnet 5.5 reject `thinking: disabled`, which Haiku 5.5 accepts at `high` effort or below. Reason: each returns a 400 error. (platform: Anthropic)

## Tool use
- Write detailed tool descriptions: what the tool does, when and when not to use it, each parameter and its format, and its limits. Reason: descriptions matter most to correct tool use. (Anthropic, OpenAI)
- Keep few tools available up front: merge actions always taken together, group tools under a service name or namespace, and defer rarely used tools behind tool search. Reason: fewer, clearer choices mean fewer wrong picks and fewer input tokens. (Anthropic, OpenAI)
- Say in the system prompt when to use the tools and when not, instead of forcing a call. Reason: it steers tool use without skipping thinking. (Anthropic, OpenAI)
- Constrain output to a schema (`strict: true` on tools, structured outputs for JSON answers) wherever the output is parsed. Reason: constrained output cannot break the parser. (Anthropic, OpenAI, Eugene Yan)
- Return only the fields the model needs, with stable readable IDs, and paginate or truncate long results. Reason: bloated results waste context. (one witness: Anthropic)
- Forced tool use (`tool_choice` `any` or `tool`) returns 400 on Fable 5.2, Opus 5.5 and Sonnet 5.5; use `auto` with strict tools or structured outputs. Reason: these models reject it. (platform: Anthropic)
- Use the SDK tool runner for plain loops, bounded by `max_iterations`, and a manual loop for approvals, custom logging or conditional steps; use server tools (web search, web fetch, code execution) when Anthropic should run the tool. Reason: neither needs your own loop or handler code. (platform: Anthropic)

## Prompt caching
- Put stable content first and anything that changes per request last, and append to history instead of rewriting it. Reason: a cache matches an exact prefix only. (Anthropic, OpenAI)
- Caching covers `tools`, then `system`, then `messages`; use automatic caching for multi-turn chat, or an explicit breakpoint on the last stable block. Reason: a change at one level invalidates it and every later level. (platform: Anthropic)
- Use the 1-hour cache when about 1 gap in 20 between requests falls between 5 minutes and an hour, and for batches; otherwise keep the 5-minute default. Reason: a miss rewrites the whole prefix at the write price. (platform: Anthropic)
- Watch cache hit rates after each change; on Claude, prompts under the minimum (512 tokens on current models) are not cached and no error is returned. Reason: a silent miss costs full price. (Anthropic, OpenAI)
- Keep tools, system prompt, `tool_choice`, effort, thinking settings, speed, output format and JSON key order stable mid-conversation. Reason: each change discards cache. (platform: Anthropic)
- Cache or precompute whole responses where the same requests repeat, and invalidate them when the source changes. Reason: a lookup takes milliseconds where generation takes seconds. (OpenAI, Eugene Yan)

## Context management
- Send the smallest set of high-signal context the task needs, and evaluate at the context sizes you will use. Reason: accuracy falls as context grows. (Anthropic, OpenAI)
- Use server-side compaction for long conversations and agents, preferring compaction on demand (beta `compact-2026-09-04`). Reason: it keeps long loops from carrying their whole history. (platform: Anthropic)
- Count tokens with the free `count_tokens` endpoint, and recount when changing models. Reason: Claude 4.7 and later models use a tokenizer that yields about 30% more tokens for the same text, so per-token prices mislead across models. (platform: Anthropic)

## Cost, latency and reliability
- Measure time to first token and end-to-end latency on representative traffic before changing anything. Reason: the slowest part may not be the model call. (Anthropic, OpenAI)
- Cut latency in this order: model and effort, then shorter prompts and answers, then streaming interactive responses. Reason: generated tokens dominate the wait, and output costs five times input on current Claude models. (Anthropic, OpenAI)
- Retry only temporary failures, following `retry-after` and `x-should-retry`, with exponential backoff, jitter, and a limit on attempts and total time; do not stack your own retries on the SDK's. Reason: unbounded or doubled retries multiply load and cost. (Anthropic, OpenAI)
- Tell spend and billing errors from rate limits, and do not retry them. Reason: on Claude a tier spend-cap 429 has no `retry-after` and a spend limit you set returns 400; neither clears by retrying. (Anthropic, OpenAI)
- Ramp traffic up gradually, and set spend alerts and a hard spend limit for each workspace or project. Reason: sharp rises return 429 even under the limits, and a usage-billed service can run away; on Claude, cache reads do not count toward the input-token limit. (Anthropic, OpenAI)
- Stream long requests and log each `request_id`. Reason: the SDK does not retry an error inside a stream, and support needs the ID. (platform: Anthropic)

## Guardrails
- Let the model say "I don't know"; for long documents have it quote the source before answering, cite each claim, and show users those sources. Reason: grounding in quoted text reduces hallucination and lets users check. (Anthropic, Eugene Yan)
- Where accuracy matters most, compare several runs and restrict answers to the documents given. Reason: answers that differ between runs, or reach past the documents, flag likely hallucinations. (one witness: Anthropic)
- Check model output before it is used: structure and allowed values in code, harmful content with a moderation classifier. Reason: a model's output is not trusted input. (OpenAI, Eugene Yan)
- Red-team the application with adversarial and prompt-injection inputs before launch, and monitor after. Reason: attacks that were not tried are not defended. (Anthropic, OpenAI)
- On Claude, put untrusted content only in tool results, labelled by source, state an untrusted-content policy in the system prompt, screen inputs and tool output with a small model, and give tools least privilege in a sandbox. Reason: Claude treats instructions inside tool results as data, and a successful injection can then do little. (platform: Anthropic)
- Tell users what the feature can and cannot do, make feedback easy, and record implicit signals (accepted, edited, ignored). Reason: calibrated users keep trust when the model errs, and feedback feeds the eval set. (OpenAI, Eugene Yan)

## Reducing cost without losing quality
- Turn on prompt caching for every repeated prefix. Reason: cached input costs a small fraction of the price, and in Anthropic's measurements it was usually the largest saving. (Anthropic, OpenAI)
- Batch work no one is waiting on (evals, backfills, scheduled jobs). Reason: about half price for the same output, in exchange for results within 24 hours. (Anthropic, OpenAI, Eugene Yan)
- Use the smallest model and lowest effort that pass your evals. Reason: the eval holds quality while cost falls with model and effort. (Anthropic, OpenAI)
- Trim tokens: prune prompts of rules the model no longer needs, ask for short answers, defer tool definitions, filter retrieval. Reason: every token is paid for on every turn. (Anthropic, OpenAI)
- Where outcomes are checkable, run at low effort and re-run only the failures at high. Reason: in Anthropic's test this cost about 40% less than running all at `high`, for the same pass rate. (one witness: Anthropic)

## Rulings
- Prefill and scratchpads: Eugene Yan (2024) advises prefilling Claude's reply and a hand-written scratchpad; Anthropic's docs say current models reject prefill with a 400 error and that a hand-rolled scratchpad conflicts with the model's own thinking. Ruled: use thinking and structured outputs, not prefill or a scratchpad. Ground: step 2, the platform's owner on a fact about its platform.
- Grading scales: Anthropic's tips allow a 1 to 5 scale; OpenAI and Eugene Yan find pass or fail and pairwise labels more reliable. Ruled: binary or pairwise labels; where a scale is kept, anchor each level with an example. Ground: step 3, two seats against one.
- Synthetic eval cases: Anthropic and OpenAI suggest a model to generate more cases; Eugene Yan finds synthetic defects unlike production. Ruled: generate cases to fill gaps, but add real production samples and never rely on synthetic cases alone. Ground: step 3, all three hold that the set must mirror production, so they agree once read in context.

## Recent API changes to know
- 2026-09-22 Opus 5.5; 2026-09-28 Sonnet 5.5; 2026-10-07 Haiku 5.5; 2026-11-09 Fable 5.2 and Mythos 5.2, whose thinking blocks work only in the account that made them. Reason: dates of the current models. (platform: Anthropic)
- 2026-10-21: API version `2026-10-21` (sampling parameters rejected, keys sent as `Authorization: Bearer`, new SDK major versions); 2026-10-28: maximum request size 128 MB; 2026-11-30: fast mode removed from Opus 4.8; 2026-12-09: async tools, so a slow tool can answer "running" and send its result later; computer use's current toolset is `computer_toolset_20260801`, out of beta since August 2026, and `computer_20251124` breaks on Opus 5.5 and Fable 5.2. Reason: older SDKs send older API versions, and each change alters what a request may do. (platform: Anthropic)

## Changed since last refresh
- Rebuilt on three seats chosen by an agent (Anthropic, OpenAI, Eugene Yan; none locked); every point names who holds it, and the old reference numbers are gone. Headings: "Current models (from [1][2])" is now "Current models", its table turned into points, and "Sources (all fetched 2026-11-27)" is now "Sources"; new are Building the application, Reducing cost without losing quality and Rulings. Challenge: Eugene Yan against Hamel Husain, with Chip Huyen considered; neither challenger's site could be read, so Eugene Yan stays. No point was dropped.
- Updated: Sonnet 4.5 is retired; Haiku 5.5's price depends on prompt length; thinking text is omitted by default; Sonnet 5.5 and Fable 5.2 also reject `thinking: disabled`; the prefix check; a spend limit you set returns 400; async tools; computer use's current toolset came out of beta in August 2026 (the old file dated it 2026-11-09 in error). New from OpenAI and Eugene Yan: accuracy targets, retrieval against fine-tuning, examples, split prompts, eval method, grader alignment and biases, response caching, latency measurement, retry limits, output checks, telling users the limits.

## Sources
1. https://platform.claude.com/docs/en/about-claude/models/overview (fetched 2026-12-12)
2. https://platform.claude.com/docs/en/about-claude/models/choosing-a-model (fetched 2026-12-12)
3. https://platform.claude.com/docs/en/about-claude/pricing (fetched 2026-12-12)
4. https://platform.claude.com/docs/en/about-claude/model-deprecations (fetched 2026-12-12)
5. https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence (fetched 2026-12-12)
6. https://platform.claude.com/docs/en/build-with-claude/prompt-caching (fetched 2026-12-12)
7. https://platform.claude.com/docs/en/build-with-claude/thinking (fetched 2026-12-12)
8. https://platform.claude.com/docs/en/build-with-claude/effort (fetched 2026-12-12)
9. https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview (fetched 2026-12-12)
10. https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools (fetched 2026-12-12)
11. https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-runner (fetched 2026-12-12)
12. https://platform.claude.com/docs/en/build-with-claude/structured-outputs (fetched 2026-12-12)
13. https://platform.claude.com/docs/en/build-with-claude/compaction (fetched 2026-12-12)
14. https://platform.claude.com/docs/en/build-with-claude/token-counting (fetched 2026-12-12)
15. https://platform.claude.com/docs/en/test-and-evaluate/develop-tests (fetched 2026-12-12)
16. https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations (fetched 2026-12-12)
17. https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/mitigate-jailbreaks (fetched 2026-12-12)
18. https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-latency (fetched 2026-12-12)
19. https://platform.claude.com/docs/en/api/rate-limits (fetched 2026-12-12)
20. https://platform.claude.com/docs/en/api/errors (fetched 2026-12-12)
21. https://platform.claude.com/docs/en/release-notes/overview (fetched 2026-12-12)
22. https://platform.claude.com/docs/en/api/migration-2026-10-21 (fetched 2026-12-12)
23. https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents (fetched 2026-12-12)
24. https://www.anthropic.com/engineering/writing-tools-for-agents (fetched 2026-12-12)
25. https://www.anthropic.com/engineering/building-effective-agents (fetched 2026-12-12)
26. https://developers.openai.com/api/docs/guides/production-best-practices (fetched 2026-12-12)
27. https://developers.openai.com/api/docs/guides/evaluation-best-practices (fetched 2026-12-12)
28. https://developers.openai.com/api/docs/guides/model-selection (fetched 2026-12-12)
29. https://developers.openai.com/api/docs/guides/cost-optimization (fetched 2026-12-12)
30. https://developers.openai.com/api/docs/guides/latency-optimization (fetched 2026-12-12)
31. https://developers.openai.com/api/docs/guides/prompt-caching (fetched 2026-12-12)
32. https://developers.openai.com/api/docs/guides/rate-limits (fetched 2026-12-12)
33. https://developers.openai.com/api/docs/guides/safety-best-practices (fetched 2026-12-12)
34. https://developers.openai.com/api/docs/guides/optimizing-llm-accuracy (fetched 2026-12-12)
35. https://developers.openai.com/api/docs/guides/function-calling (fetched 2026-12-12)
36. https://eugeneyan.com/writing/llm-patterns (fetched 2026-12-12)
37. https://eugeneyan.com/writing/prompting (fetched 2026-12-12)
38. https://eugeneyan.com/writing/llm-evaluators (fetched 2026-12-12)
39. https://eugeneyan.com/writing/eval-process (fetched 2026-12-12)
40. https://eugeneyan.com/writing/product-evals (fetched 2026-12-12)
