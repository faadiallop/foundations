Last refreshed: 2026-12-12

Seats: Anthropic; OpenAI; Simon Willison

# Designing Agents, Subagents and Multi-Agent Systems

Scope: building systems in which a model calls tools in a loop toward a goal: when to use an agent at all, how to split work between agents, how to design the tools they call, how to manage their context and memory, how to run them for long tasks, and how to contain them. Scale it to the project: a small project needs one agent with a few well-described tools, a turn limit, a sandbox and a handful of test cases, not a fleet of subagents. Each point ends with who holds it: two or more seats make a rule; one witness is marked; a fact about Claude's own products comes from Anthropic's documents and is marked as the platform's. The bracketed numbers point to the Sources.

## Start simple
- Start with the simplest thing that works, often one well-prompted call or a fixed workflow; use an agent only where the steps cannot be predicted or the rules grow unwieldy. Reason: agents trade latency and cost for performance. [1][16] (Anthropic, OpenAI)
- An agent is a model running tools in a loop toward a goal, with a stopping condition. [1][16][32] (Anthropic, OpenAI, Simon Willison)
- Use workflows (fixed code paths) for well-defined tasks, and orchestrate in code where determinism matters: chaining, routing, parallel runs, evaluator loops. [1][22] (Anthropic, OpenAI)
- Get the most from one agent before splitting work across several; split only for complex branching logic or for tools that overlap or overload. [3][16][36] (Anthropic, OpenAI, Simon Willison)
- Prefer direct API calls to heavy frameworks, or learn the framework's internals; a simple tool loop is a few dozen lines. Reason: abstraction hides the prompts and makes faults harder to find. [1][37] (Anthropic, Simon Willison)
- Give every loop a stopping condition such as a maximum turn count, and test agents in a sandbox before release. Reason: errors compound in autonomous loops. [1][16][24][32] (Anthropic, OpenAI, Simon Willison)
- Give the agent ground truth from its environment at each step (tool results, test runs) and a clear success criterion. Reason: agents do best on problems with clear success criteria that need trial and error. [1][10][31] (Anthropic, Simon Willison)
- Prototype with the most capable model to set an evaluation baseline, then try smaller models against it. [16] (one witness: OpenAI)
- Treat each harness component as an assumption about what the model cannot do, and re-test it, one at a time, on each new model. [6] (one witness: Anthropic)

## Multi-agent orchestration
- Use an orchestrator with parallel workers only for broad, parallel, high-value tasks. Reason: multi-agent research used about 15 times the tokens of chat, and it suits poorly work that needs shared context, such as most coding. [3] (one witness: Anthropic)
- Use agents as tools when one agent should own the final answer, and a handoff when a specialist should own the rest of the turn. [16][20][22] (one witness: OpenAI)
- Use a subagent chiefly to keep the main context clean: verbose work (searching, test runs) goes to a fresh context and only a condensed result comes back. [4][14][36] (Anthropic, Simon Willison)
- Give each subagent an objective, an output format, guidance on tools and sources, and clear boundaries. Reason: vague delegation caused duplicated work. [3] (one witness: Anthropic)
- State in the prompt how much effort a task deserves (one agent and a few calls for simple work, many subagents only for complex work). Reason: early versions spawned too many. [3] (one witness: Anthropic)
- Have subagents write large outputs to files and return references. Reason: it avoids a game of telephone and saves tokens. [3][6] (one witness: Anthropic)
- Run independent subtasks in parallel. Reason: parallel subagents and tool calls cut research time by up to 90 per cent. [3][22][36] (Anthropic, OpenAI, Simon Willison)
- A receiving agent in a handoff sees the whole history by default; filter or redact what it does not need. [20] (one witness: OpenAI)
- Evaluate end states on a small set of realistic cases (about 20 at first), with a model grader that uses a rubric, plus human review; draw cases from real traces and compare before and after each change. [2][3][16][22] (Anthropic, OpenAI)

## Tool design (the agent-computer interface)
- Build a few deliberate tools for the workflows that matter, not one tool per API endpoint, and keep their purposes from overlapping. Reason: overlap confuses the model more than count does. [2][16][28] (Anthropic, OpenAI)
- Combine calls that always run in sequence, and do not make the model supply arguments the code already knows. [2][28] (Anthropic, OpenAI)
- Group tools under clear prefixes or namespaces by service and resource. [2][19] (Anthropic, OpenAI)
- Describe each tool as for a new colleague: its purpose, when to use it and when not, each parameter and its format, and what it returns; an intern given only the description should use it correctly. [1][2][28] (Anthropic, OpenAI)
- Design parameters so mistakes are hard to make: enums and structure over free text, unambiguous names, absolute paths. [1][2][28] (Anthropic, OpenAI)
- Return high-signal, readable fields rather than opaque IDs, and offer concise and detailed response modes. [2] (one witness: Anthropic)
- Paginate, filter and truncate large results by default, and say how to narrow the request. [2] (one witness: Anthropic)
- Make errors actionable and return them to the model so it can recover. [2][19] (Anthropic, OpenAI)
- Mark how dangerous each tool is (read-only or writing, reversible or not, open to the outside or not), and expose only read-only tools to a read-only request. [2][16][19] (Anthropic, OpenAI)
- Show a tool's use by one or a few realistic examples where the schema alone is ambiguous. [8][28][31] (Anthropic, OpenAI, Simon Willison)
- Where an agent can run code, consider exposing tools as code or shell commands it already knows, so that it filters data before the data reaches context. [7][31] (Anthropic, Simon Willison)
- Load tool definitions on demand (tool search) once there are many tools, keeping the few most used always loaded. [8][19][28] (Anthropic, OpenAI)
- Improve tools by evaluation: run realistic multi-call tasks, read the transcripts, and let an agent propose fixes, checked on held-out cases. [2][3] (one witness: Anthropic)
- Claude Code caps a tool's output at 25,000 tokens by default. [2][15] (platform: Anthropic)

## Context engineering and memory
- Treat context as a finite budget: find the smallest set of high-signal tokens. Reason: quality falls as context grows. [4][12][36] (Anthropic, Simon Willison)
- Write the system prompt at the right altitude, specific enough to guide and general enough to leave the model room; start minimal and add for observed failures, with a few canonical examples rather than a list of edge cases. [4] (one witness: Anthropic)
- Retrieve just in time: keep references (paths, queries) and load data when needed rather than up front. [4] (one witness: Anthropic)
- For long tasks, use compaction, clearing of old tool results, notes kept outside the context, and subagents. [4][12] (one witness: Anthropic)
- Tell agents what memory is for, not rigid rules for it. Reason: a rule to record only failures cut the gains. [5] (one witness: Anthropic)
- Keep always-loaded memory small, as an index to detail stored elsewhere, and consolidate it periodically against the record. [5] (one witness: Anthropic)
- Give each memory item one writer. Reason: agents sharing one table overwrote each other's work. [5] (one witness: Anthropic)
- Claude Code loads the first 200 lines or 25 KB of MEMORY.md at start. [5] (platform: Anthropic)
- Use on-demand compaction where the API offers it, and context editing to clear old tool results by rule. [12] (platform: Anthropic)

## Security and containment
- Treat every token from outside (pages, mail, files, tool results, text the user pastes) as able to take control of the agent's next actions. Reason: models cannot reliably tell instructions from data. [9][29][30] (Anthropic, Simon Willison)
- Do not let one agent combine private data, untrusted content and a way to send data out, or untrusted input, sensitive access and the power to change state, without a person or a deterministic check in the loop. [29][34] (one witness: Simon Willison)
- Put containment in the environment first and the model layer second: sandbox the files, secrets and network an agent can reach. [9][31] (Anthropic, Simon Willison)
- Treat a network allowlist as a capability grant: each allowed host is a possible route for data to leave. [9][31] (Anthropic, Simon Willison)
- Keep long-lived credentials out of the sandbox, behind a vault or proxy; where an agent must hold one, scope it to test or staging and cap what it can spend. [9][11][31] (Anthropic, Simon Willison)
- Prefer deterministic boundaries to frequent approval prompts. Reason: users approved 93 per cent of prompts, and approval fatigue makes people say yes to everything. [9][33] (Anthropic, Simon Willison)
- Keep a person responsible for consequential decisions, and escalate to one when an action is high-risk or irreversible. Reason: a computer cannot be held accountable. [16][25][32] (OpenAI, Simon Willison)
- Enforce authorization inside the tool or its server; hiding a tool from the model does not authorize anything. [19] (one witness: OpenAI)
- Do not trust a subagent's output more than raw tool output: an injected worker taints what it returns. [9][30] (Anthropic, Simon Willison)
- Use classifiers and guardrails only as one layer among others, never as the defence. Reason: in security 99 per cent is a failing grade, and adaptive attacks beat a dozen published defences. [9][16][21][33][34] (Anthropic, OpenAI, Simon Willison)
- Where the task allows, constrain the design so untrusted input cannot choose actions: plan before reading untrusted data, quarantine the model that reads it, or pass only structured results back. [30][33] (one witness: Simon Willison)

## Long-running agents
- Start a long task with an initializer session: a start script, a feature list in JSON with every item marked failing, a progress file and a first commit. Reason: the model overwrote JSON less often than prose. [10] (one witness: Anthropic)
- Work one feature per session, verify it end to end as a user would, commit it, and leave the work clean. [10] (one witness: Anthropic)
- Keep a durable session log outside the harness so that a stateless harness can restart and resume. [11][24][26] (Anthropic, OpenAI)
- After a run stops at its turn limit or fails, inspect the side effects already done before retrying, and give consequential tools idempotency keys. [24][25] (one witness: OpenAI)
- Use a separate, skeptical evaluator, calibrated with scored examples, to judge long or subjective work. Reason: agents grade their own work too kindly. [6][22] (Anthropic, OpenAI)
- Trace every run in production. [3][27] (Anthropic, OpenAI)
- Keep sensitive data out of traces and stored run state unless it is needed. [24][27] (one witness: OpenAI)

## Claude Agent SDK and Claude Code subagents
- Choose the surface by who runs the loop: the Agent SDK, the CLI, the client SDK with a tool runner, or Managed Agents. [13] (platform: Anthropic)
- Agent SDK products authenticate with an API key and must not be branded "Claude Code". [13] (platform: Anthropic)
- Keep subagent descriptions short and specific, so each singles out one subagent ("use proactively" invites delegation); detail goes in the body, which loads only when the subagent runs. [14] (platform: Anthropic)
- Restrict each subagent's tools, set its model and effort, and check project subagents into version control. [14] (platform: Anthropic)
- A normal subagent gets its own prompt, the delegation message and the CLAUDE.md files, but not the conversation; a fork inherits the conversation and shares the prompt cache. Restate in the delegation message any rule from the conversation that it needs. [14] (platform: Anthropic)
- Subagents nest three levels deep by default, at least 20 run at once, each spends its own tokens, and their results land in the parent's context. [14] (platform: Anthropic)

## Reducing cost without losing quality
- Use the cheapest model that meets the bar for each agent: a small model for workers, readers and quarantined steps, the strongest only where planning needs it. [16][33][36] (OpenAI, Simon Willison)
- Avoid fan-out that the task does not need. Reason: multi-agent runs cost many times the tokens of one agent. [3][36] (Anthropic, Simon Willison)
- Defer tool definitions and process data in code rather than in context. Reason: tool search cut definition tokens by 85 per cent, and code execution cut one task from 150,000 tokens to 2,000. [7][8][19] (Anthropic, OpenAI)
- Keep earlier conversation content unchanged so that the prompt cache is reused. [37] (one witness: Simon Willison)
- Run a cheap blocking guardrail before an expensive agent when a tripped check should stop the spend. [21] (one witness: OpenAI)
- Add an evaluator or other harness part only where it lifts results beyond what the model does alone. Reason: a full harness run cost about 20 times a solo run. [6] (one witness: Anthropic)

## Rulings
- Simon Willison says the root agent can review its own output; Anthropic and OpenAI use a separate evaluator. Use a separate evaluator for long or subjective work, and self-review for routine checks. Ground: step 3, two against one, with step 4 for routine work.
- Anthropic adds tool-use examples (accuracy 72 to 90 per cent); OpenAI warns that examples may hurt reasoning models. Add a few examples only where a tool is ambiguous and an evaluation shows they help. Ground: step 4, the lower cost that still meets the bar.
- OpenAI puts approval-sensitive tools behind human approval; Anthropic and Simon Willison find frequent approvals wear thin. Make deterministic boundaries the main control, and keep approvals for the few high-risk actions. Ground: step 3, two against one.

## Changed since last refresh
- Rebuilt on three seats chosen by an agent, none locked; pages fetched 2026-12-12 and read in full except where Sources says otherwise.
- Headings kept: Start simple; Multi-agent orchestration; Tool design (the agent-computer interface); Context engineering and memory; Long-running agents; Claude Agent SDK and Claude Code subagents. Added: Security and containment; Reducing cost without losing quality; Rulings. The heading "Sources (all fetched 2026-11-27)" is now "Sources", with a date on each entry.
- Corrected from the platform's sub-agents page: a normal subagent does load the CLAUDE.md files; only the conversation is withheld.
- Challenge: Simon Willison against Google (its agent kit documentation and security research). Google's own pages were refused this session, so no judge could find for it, and the seat stays.
- Dropped as sources: the Anthropic engineering index (it only gave dates) and the dynamic-workflows post (never reached).

## Sources
1. https://www.anthropic.com/engineering/building-effective-agents (fetched 2026-12-12)
2. https://www.anthropic.com/engineering/writing-tools-for-agents (fetched 2026-12-12)
3. https://www.anthropic.com/engineering/multi-agent-research-system (fetched 2026-12-12)
4. https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents (fetched 2026-12-12)
5. https://www.anthropic.com/engineering/components-of-agent-memory (fetched 2026-12-12)
6. https://www.anthropic.com/engineering/harness-design-long-running-apps (fetched 2026-12-12)
7. https://www.anthropic.com/engineering/code-execution-with-mcp (fetched 2026-12-12)
8. https://www.anthropic.com/engineering/advanced-tool-use (fetched 2026-12-12)
9. https://www.anthropic.com/engineering/how-we-contain-claude (fetched 2026-12-12)
10. https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents (fetched 2026-12-12)
11. https://www.anthropic.com/engineering/managed-agents (fetched 2026-12-12)
12. https://platform.claude.com/docs/en/build-with-claude/compaction (fetched 2026-12-12)
13. https://code.claude.com/docs/en/agent-sdk/overview (fetched 2026-12-12)
14. https://code.claude.com/docs/en/sub-agents (fetched 2026-12-12)
15. https://code.claude.com/docs/en/mcp (fetched 2026-12-12; only the section on output limits read)
16. https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf (fetched 2026-12-12)
17. https://openai.github.io/openai-agents-python/ (fetched 2026-12-12)
18. https://openai.github.io/openai-agents-python/agents/ (fetched 2026-12-12)
19. https://openai.github.io/openai-agents-python/tools/ (fetched 2026-12-12)
20. https://openai.github.io/openai-agents-python/handoffs/ (fetched 2026-12-12)
21. https://openai.github.io/openai-agents-python/guardrails/ (fetched 2026-12-12)
22. https://openai.github.io/openai-agents-python/multi_agent/ (fetched 2026-12-12)
23. https://openai.github.io/openai-agents-python/context/ (fetched 2026-12-12)
24. https://openai.github.io/openai-agents-python/running_agents/ (fetched 2026-12-12)
25. https://openai.github.io/openai-agents-python/human_in_the_loop/ (fetched 2026-12-12)
26. https://openai.github.io/openai-agents-python/sessions/ (fetched 2026-12-12; read in part)
27. https://openai.github.io/openai-agents-python/tracing/ (fetched 2026-12-12; read in part)
28. https://developers.openai.com/api/docs/guides/function-calling (fetched 2026-12-12; the best-practice and token sections read)
29. https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/ (fetched 2026-12-12)
30. https://simonwillison.net/2025/Jun/13/prompt-injection-design-patterns/ (fetched 2026-12-12)
31. https://simonwillison.net/2025/Sep/30/designing-agentic-loops/ (fetched 2026-12-12)
32. https://simonwillison.net/2025/Sep/18/agents/ (fetched 2026-12-12)
33. https://simonwillison.net/2025/Apr/11/camel/ (fetched 2026-12-12)
34. https://simonwillison.net/2025/Nov/2/new-prompt-injection-papers/ (fetched 2026-12-12)
35. https://simonwillison.net/guides/agentic-engineering-patterns/ (fetched 2026-12-12)
36. https://simonwillison.net/guides/agentic-engineering-patterns/subagents/ (fetched 2026-12-12)
37. https://simonwillison.net/guides/agentic-engineering-patterns/how-coding-agents-work/ (fetched 2026-12-12)
