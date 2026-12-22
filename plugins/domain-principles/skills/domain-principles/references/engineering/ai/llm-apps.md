Last refreshed: 2026-12-12

Seats: Anthropic; OpenAI; Lauren Tan
Locked: Lauren Tan

# Designing Applications on the Claude API

Scope: applications that call a language model through an API, built on Claude: choosing the model, building and evaluating the application, thinking and effort, tools, caching, context, cost, latency, reliability and guardrails. Scale it to the application: a small internal tool needs a few dozen labelled cases, caching, a spend limit and bounded retries, not a fleet of graders or fine-tuning. Each point ends with who holds it: two or more seats make a rule; one witness is marked; a fact about the Claude platform comes from Anthropic's own documents and is marked (platform: Anthropic). The seats are Anthropic (its Claude API docs and engineering posts), OpenAI (its API guides on production, evals, cost and latency) and Lauren Tan (her pstack, read as code in its public repository; she writes for coding agents and skills, so her points reach applications by inference). Agents and tool design: see `agent-design.md`; prompts: see `prompting.md`.

## Current models
- Claude Fable 5.2 (`claude-fable-5-2`): $8 in and $40 out per million tokens, default effort `high`, for demanding reasoning and long-horizon agentic work (Claude Mythos 5.2 is the same model, for verified organisations only); Claude Opus 5.5 (`claude-opus-5-5`): $4 and $20, default effort `medium`, for long-running agentic coding and knowledge work. Reason: price and role set the choice. (platform: Anthropic)
- Claude Sonnet 5.5 (`claude-sonnet-5-5`): $2 and $10, default effort `high`, for well-scoped coding, agent and enterprise work at speed; Claude Haiku 5.5 (`claude-haiku-5-5`): $0.10 and $0.50 for prompts up to 100,000 tokens ($0.50 and $2.50 above), default effort `medium`, the fastest, for classification, extraction, routing and subagent work at volume. Reason: as above. (platform: Anthropic)
- All four take text and images and have a 1M-token context, 128K output, adaptive thinking and a June 2026 knowledge cutoff; none retires before September to November 2027. Reason: limits a design must fit. (platform: Anthropic)
- Cache reads cost 0.025x the input price on Fable 5.2, 0.05x on Opus 5.5 and Sonnet 5.5, and 0.1x on other models; a 5-minute cache write costs 1.25x and a 1-hour write 2x; the Batch API takes 50% off, and the discounts stack; fast mode gives up to 2.5x output speed at twice the price on Fable 5.2 and Opus 5.5, not with the Batch API. Reason: these multipliers decide most of the bill. (platform: Anthropic)
- Opus 5, Opus 4.8 to 4.6, Sonnet 5, Sonnet 4.6 and Haiku 4.5 are still active; Opus 4.5 is deprecated and retires on 2027-01-22 (replacement Opus 5.5); Sonnet 4.5 retired on 2026-11-30. Reason: requests to a retired model fail. (platform: Anthropic)
- Read limits and capabilities from the Models API instead of hard-coding them. Reason: they differ by model and change. (platform: Anthropic)

## Choosing a model
- Choose and change models by an eval set built from your own prompts and data, not by public benchmarks or habit, and run it again on each new model. Reason: only your own cases show which model meets your bar. (Anthropic, OpenAI)
- Get the task working at full quality first, then try lower effort and smaller models on the same eval, and keep the cheapest that still passes. Reason: cutting cost first hides what good output looks like. (Anthropic, OpenAI)
- On Claude, start with Opus 5.5 at its default effort, and move to Fable 5.2 only when evals on Opus 5.5 at `xhigh` or `max` still fall short; start from Haiku 5.5 for prototypes and high-volume work with checkable outputs. Reason: these are the docs' stated starting points. (platform: Anthropic)
- Give frequent, bounded tasks the smallest model that passes, and send only the hard steps to a stronger one (on Claude, an executor that consults an advisor, or an orchestrator with cheaper workers). Reason: most tokens are then billed at the lower rate. (Anthropic, OpenAI)
- Try two or three effort settings on the eval before switching models. Reason: effort trades quality against cost and latency within one model, and is the cheaper change. (Anthropic, OpenAI)
- Compare models on cost per completed task, and price the hardest tenth of the work, not the median. Reason: a failed task still bills its tokens, then the retry. (one witness: Anthropic)

## Building the application
- Use the simplest design that meets the bar, and add retrieval, extra steps, fine-tuning or more agents only when evals show the need. Reason: each addition costs latency, money and upkeep. (Anthropic, OpenAI)
- Set the accuracy target from what a failure costs and what is realistically reachable (prior results, human performance), not from perfection. Reason: an unreachable target stalls the work. (Anthropic, OpenAI)
- Add retrieval when the model lacks knowledge (new, private or changing facts), and examples, or fine-tuning where it is offered, when its behaviour is inconsistent. Reason: each lever fixes a different failure. (one witness: OpenAI)
- Give the model a few good examples of the task and its output. Reason: examples steer format and quality more reliably than description alone. (Anthropic, OpenAI)
- Split a catch-all prompt into single-purpose steps where one prompt does several jobs badly, and route the easy steps to a smaller model. Reason: each step is easier to get right, test and price. (Anthropic, OpenAI)

## Evaluation
- Build evals before the feature and run them on every change (see Rulings). Reason: without them every change is a guess. (Anthropic, OpenAI)
- Write success criteria that are specific and measurable, across several dimensions (accuracy, consistency, latency, cost). Reason: "good" cannot be tested. (Anthropic, OpenAI)
- Fix the cases, the checks, the rule for leaving a run out and the pass mark before a run, and never change them to suit the result. Reason: a bar set after the results bends to them. (one witness: Lauren Tan)
- Make the eval set mirror production traffic, with edge and adversarial cases; keep adding real samples from logs, and let cases a model wrote extend the real ones. Reason: a set unlike the traffic passes a product that fails users. (Anthropic, OpenAI)
- Write each case as a real user would type it, with the context that user would have and nothing that shows it is a test. Reason: a model that knows it is tested behaves differently. (one witness: Lauren Tan)
- Include cases where the behaviour should not appear, as well as cases where it should. Reason: a one-sided set rewards a system that overdoes it. (Anthropic, Lauren Tan)
- Grade automatically where you can, favouring many cases over few hand-graded ones. Reason: volume catches what a small set misses. (Anthropic, OpenAI)
- Settle every objective criterion with a check in code first, and keep a judge with a clear, specific rubric for what code cannot settle. Reason: code is the fastest and most reliable grader, but misses nuance. (Anthropic, OpenAI, Lauren Tan)
- Read the outputs, name the failure modes, form a hypothesis, and run each change against an unmodified control on the same cases. Reason: a score alone does not say why the system fails, nor whether the change moved it. (OpenAI, Lauren Tan)
- Ask a model grader for pass or fail, or for the better of two outputs, not for an open-ended judgement (see Rulings). Reason: a model judges between options more reliably. (one witness: OpenAI)
- Before trusting a model grader, measure its agreement with human labels, and keep people sampling production output after. Reason: an unaligned grader measures the wrong thing at scale. (Anthropic, OpenAI)
- Grade with a different model from the one that wrote the output; Lauren Tan wants one from another vendor. Reason: a review of its own work is no substitute for an outside one. (Anthropic, Lauren Tan)
- Hide from whoever grades, person or model, which version or model wrote each output. Reason: a grader who knows the source can favour it. (OpenAI, Lauren Tan)
- In pairwise grading, control for the order of the pair and for length; Lauren Tan runs each pair in both orders and counts a verdict that flips as a tie. Reason: model graders favour a position and longer answers. (OpenAI, Lauren Tan)
- Run a case several times where chance could flip the verdict, and do not read a gap smaller than the noise as a difference. Reason: the same input can pass once and fail the next time. (Anthropic, Lauren Tan)
- Read outputs and transcripts yourself before trusting a score or a judge: rule out grading faults, runs that never did the task and runs that saw one another, and where you disagree suspect the judge or the rubric. Reason: a score can measure something other than the work. (Anthropic, Lauren Tan)
- Change one thing at a time, run the same evals again, and test a change of several parts with parts left out; keep only what beats the noise and breaks nothing that passed. Reason: stacked changes hide which one helped, and dead parts ride along. (OpenAI, Lauren Tan)

## Thinking and effort
- Set depth with `output_config.effort`, not with a scratchpad written into the prompt; `budget_tokens` returns a 400 error on current models. Reason: manual thinking budgets are no longer accepted, and some models may decline a prompt that asks them to write out their reasoning. (platform: Anthropic)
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
- Constrain output to a schema (`strict: true` on tools, structured outputs for JSON answers) wherever the output is parsed. Reason: constrained output cannot break the parser. (Anthropic, OpenAI)
- Return only the fields the model needs, with stable readable IDs, and paginate or truncate long results. Reason: bloated results waste context. (one witness: Anthropic)
- Forced tool use (`tool_choice` `any` or `tool`) returns 400 on Fable 5.2, Opus 5.5 and Sonnet 5.5; use `auto` with strict tools or structured outputs. Reason: these models reject it. (platform: Anthropic)
- Use the SDK tool runner for plain loops, bounded by `max_iterations`, and a manual loop for approvals, custom logging or conditional steps; use server tools (web search, web fetch, code execution) when Anthropic should run the tool. Reason: neither needs your own loop or handler code. (platform: Anthropic)

## Prompt caching
- Put stable content first and anything that changes per request last, and append to history instead of rewriting it. Reason: a cache matches an exact prefix only. (Anthropic, OpenAI)
- Caching covers `tools`, then `system`, then `messages`; use automatic caching for multi-turn chat, or an explicit breakpoint on the last stable block. Reason: a change at one level invalidates it and every later level. (platform: Anthropic)
- Use the 1-hour cache when about 1 gap in 20 between requests falls between 5 minutes and an hour, and for batches; otherwise keep the 5-minute default. Reason: a miss rewrites the whole prefix at the write price. (platform: Anthropic)
- Watch cache hit rates after each change; on Claude, prompts under the minimum (512 tokens on current models) are not cached and no error is returned. Reason: a silent miss costs full price. (Anthropic, OpenAI)
- Keep tools, system prompt, `tool_choice`, effort, thinking settings, speed, output format and JSON key order stable mid-conversation. Reason: each change discards cache. (platform: Anthropic)
- Cache whole responses where the same requests repeat, and invalidate them when the source changes. Reason: a stored answer needs no model call. (one witness: OpenAI)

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
- Let the model say "I don't know" or report missing evidence instead of guessing, and where it answers from documents, keep it to them and have it cite them so that users can check. Reason: permission to be unsure reduces hallucination, and a citation can be verified. (Anthropic, OpenAI)
- Where accuracy matters most, compare several runs, and for long documents have the model quote the source before answering. Reason: answers that differ between runs flag likely hallucinations, and quoting grounds the answer in the text. (one witness: Anthropic)
- Check model output in code before it is used, like any data from outside: its structure, its allowed values and the rules a schema cannot express. Reason: a model's output is not trusted input. (OpenAI, Lauren Tan)
- Screen output for harmful content with a moderation classifier. Reason: a check of structure does not see harm. (one witness: OpenAI)
- Red-team the application with adversarial and prompt-injection inputs before launch, and monitor after. Reason: attacks that were not tried are not defended. (Anthropic, OpenAI)
- On Claude, put untrusted content only in tool results, labelled by source, state an untrusted-content policy in the system prompt, screen inputs and tool output with a small model, and give tools least privilege in a sandbox. Reason: Claude treats instructions inside tool results as data, and a successful injection can then do little. (platform: Anthropic)
- Tell users what the feature can and cannot do and how to report a problem, and assign someone to review the reports. Reason: users then expect what it can do, and its errors reach someone. (one witness: OpenAI)
- Collect users' feedback, with signals such as whether the task was completed, and turn the failures it shows into eval cases. Reason: the eval set then follows real use. (Anthropic, OpenAI)

## Reducing cost without losing quality
- Turn on prompt caching for every repeated prefix. Reason: cached input costs a small fraction of the price, and in Anthropic's measurements it was usually the largest saving. (Anthropic, OpenAI)
- Batch work no one is waiting on (evals, backfills, scheduled jobs). Reason: about half price for the same output, in exchange for results within 24 hours. (Anthropic, OpenAI)
- Use the smallest model and lowest effort that pass your evals. Reason: the eval holds quality while cost falls with model and effort. (Anthropic, OpenAI)
- Trim tokens: prune prompts of rules the model no longer needs, ask for short answers, defer tool definitions, filter retrieval. Reason: every token is paid for on every turn. (Anthropic, OpenAI)
- Where outcomes are checkable, run at low effort and re-run only the failures at high. Reason: in Anthropic's test this cost about 40% less than running all at `high`, for the same pass rate. (one witness: Anthropic)

## Rulings
- How often to run evals: Anthropic and OpenAI run them on every change; Lauren Tan skips a full eval for a mechanical fix and uses only the controls that could change the decision. Ruled: run the standing automated set on every change, and keep the full comparison (control, repeated runs, judge) for a change that could alter behaviour. Ground: step 3, no seat opposes either part, so they agree once read in context.
- Grading scales: OpenAI finds pass or fail and pairwise labels more reliable, though it accepts scores; Anthropic uses correct or incorrect, and a 1 to 5 scale for nuanced qualities such as empathy; Lauren Tan has one judge score a short rubric for both versions on one scale. Ruled: pass or fail, or pairwise, wherever the question can be put that way; where a nuanced quality needs a scale, score each criterion apart, both versions in one pass, and anchor each level with an example. Ground: step 3, no seat holds a scale to be the more reliable, so they agree once read in context.

## Recent API changes to know
- 2026-09-22 Opus 5.5; 2026-09-28 Sonnet 5.5; 2026-10-07 Haiku 5.5; 2026-11-09 Fable 5.2 and Mythos 5.2, whose thinking blocks work only in the account that made them. Reason: dates of the current models. (platform: Anthropic)
- 2026-10-21: API version `2026-10-21` (sampling parameters rejected, keys sent as `Authorization: Bearer`, new SDK major versions); 2026-10-28: maximum request size 128 MB; 2026-11-30: fast mode removed from Opus 4.8; 2026-12-09: async tools, so a slow tool can answer "running" and send its result later; computer use's current toolset is `computer_toolset_20260801`, out of beta since August 2026, and `computer_20251124` breaks on Opus 5.5 and Fable 5.2. Reason: older SDKs send older API versions, and each change alters what a request may do. (platform: Anthropic)

## Changed since last refresh
- Seat changed at the owner's word, 2026-12-22: Lauren Tan sits and is locked, and Eugene Yan leaves. Anthropic and OpenAI stay, chosen by an agent and open to challenge. Every heading is kept. "Last refreshed" stays as it was, since models, prices and other platform facts were not read again.
- Eugene Yan stood on 18 points; none is dropped. Three now rest on OpenAI alone: retrieval against examples, pass or fail and pairwise labels, and response caching. Two are split, with one half each on OpenAI alone (moderation; telling users the limits). The other 13 keep two seats, though quoting before answering now rests on Anthropic alone: eight that Anthropic and OpenAI already shared, carried from 2026-12-12, and five whose second seat was found in its own pages on 2026-12-22. His details that no other seat holds are gone: held-out human labels, a tie label for subjective criteria, precomputed answers, never relying on synthetic cases alone, and users accepting, editing or ignoring an answer as signals.
- New with Lauren Tan, eight points under Evaluation: fixing checks and pass mark first, cases as real users type them, cases where the behaviour should not appear, code before a judge, blind grading, repeated runs, reading before trusting a score, and one change at a time.
- Rulings: grading scales is redone, how often to run evals is new. The ruling on prefill went because no seat now advises it, and its rule stands under Thinking and effort. The ruling on synthetic cases went because the seats left agree, and its rule is in the point on production traffic.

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
15. https://platform.claude.com/docs/en/test-and-evaluate/develop-tests (fetched 2026-12-12; read again 2026-12-22)
16. https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/ (pages reduce-hallucinations, mitigate-jailbreaks and reduce-latency, fetched 2026-12-12)
17. https://platform.claude.com/docs/en/api/rate-limits (fetched 2026-12-12)
18. https://platform.claude.com/docs/en/api/errors (fetched 2026-12-12)
19. https://platform.claude.com/docs/en/release-notes/overview (fetched 2026-12-12)
20. https://platform.claude.com/docs/en/api/migration-2026-10-21 (fetched 2026-12-12)
21. https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents (fetched 2026-12-12)
22. https://www.anthropic.com/engineering/writing-tools-for-agents (fetched 2026-12-12)
23. https://www.anthropic.com/engineering/building-effective-agents (fetched 2026-12-12)
24. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices (fetched 2026-12-22)
25. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (fetched 2026-12-22)
26. https://developers.openai.com/api/docs/guides/ (pages production-best-practices, evaluation-best-practices, model-selection, cost-optimization, latency-optimization, prompt-caching, rate-limits, safety-best-practices, optimizing-llm-accuracy and function-calling, fetched 2026-12-12)
27. https://developers.openai.com/api/docs/guides/ (pages structured-outputs, citation-formatting, prompt-guidance-gpt-5p6, model-optimization, agent-evals and promptfoo-evals, fetched 2026-12-22)
28. https://github.com/cursor/plugins/tree/48669ee2546d78385e7ef9373fa389050f03b910/pstack (read 2026-12-22; in `skills/`: the eval and hillclimb playbooks of poteto-mode, arena, benchmark-checklist, no-prose, show-me-your-work and the 24 folders named principle-*; in `docs/guide/`: 09-make-it-yours)
