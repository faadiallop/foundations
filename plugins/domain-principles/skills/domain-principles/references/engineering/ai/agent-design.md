Last refreshed: 2026-11-27

# Designing Agents, Subagents and Multi-Agent Systems

## Changed since last refresh
- First version of this file; there was no earlier refresh to compare against.

## Start simple
- Start with the simplest solution, often one well-prompted call with retrieval and examples: agents trade latency and cost for performance. [1]
- Use workflows (fixed code paths) for well-defined tasks, and agents (the model directs its own tools in a loop) for open-ended tasks where the steps cannot be predicted. [1]
- Choose the workflow pattern that fits the task: prompt chaining, routing, parallelization, orchestrator-workers, or evaluator-optimizer. [1]
- Prefer direct API calls to heavy frameworks, or learn the framework's internals: abstraction hides the prompts and makes debugging harder. [1]
- Give agents sandboxed testing, guardrails and stopping conditions such as a maximum turn count: errors compound in autonomous loops. [1][15]
- Treat each harness component as an assumption about what the model cannot do, and re-test it on each new model: harness scaffolding goes stale as models improve. [6]

## Multi-agent orchestration
- Use orchestrator-worker designs only for broad, parallel, high-value tasks: multi-agent runs used about 15x the tokens of chat, and they suit poorly work needing shared context, such as most coding. [3]
- Give each subagent an objective, an output format, tool and source guidance, and clear boundaries: vague delegation caused duplicated work. [3]
- State in the prompt how much effort to spend (simple: one agent and a few calls; complex: many subagents): early versions over-spawned. [3]
- Have subagents write large outputs to files or a store and return references: this avoids a "game of telephone" and saves tokens. [3][6]
- Use a separate evaluator agent, calibrated with criteria and examples, rather than self-critique: agents reliably overpraise their own work. [6]
- Do not trust subagent output more than raw tool output: it can carry prompt injection. [9]
- Evaluate end states, not fixed paths, starting with about 20 realistic cases and an LLM judge with a rubric plus human review: valid paths vary. [2][3]

## Tool design (the agent-computer interface)
- Build a few deliberate, non-overlapping tools rather than wrapping every endpoint: if a human cannot tell which tool to use, neither can the agent. [2][4]
- Namespace related tools (`service_resource_action`): this helps the agent tell them apart. [2]
- Return high-signal, readable fields rather than opaque IDs, and offer concise and detailed modes: this reduces hallucination and saves tokens. [2]
- Paginate, filter and truncate by default, and say how to narrow the query: Claude Code caps tool output at 25,000 tokens by default. [2][17]
- Write error messages that say what went wrong and how to fix it: agents correct themselves from them. [2]
- Describe tools as you would to a new hire, with unambiguous parameter names, and design arguments to prevent mistakes (for example, require absolute paths): small description fixes gave large gains. [1][2]
- Use deferred loading (tool search) beyond about 10 tools or 10K tokens of definitions, programmatic tool calling for large-data work, and input examples for complex parameters. [8]
- Consider exposing MCP tools as code APIs the agent calls from a sandbox: in Anthropic's example, token use fell from 150K to 2K. [7]
- Use agents to improve tools: run evals, read transcripts, and let Claude rewrite descriptions. [2][3]

## Context engineering and memory
- Treat context as finite and aim for the smallest set of high-signal tokens: quality degrades as context grows ("context rot"). [4][12]
- Write system prompts at the right altitude: start minimal and add instructions only for failures seen in testing, avoiding both brittle rules and vague guidance. [4]
- Prefer just-in-time retrieval: keep paths and queries in context and load data with tools. [4]
- For long tasks, combine compaction, clearing old tool results, notes kept outside the context, and subagents with clean contexts. [4][12]
- On the API, use server-side compaction (on-demand mode preferred) and context editing to clear old tool results by rule. [12]
- Keep the always-loaded memory small, with an index pointing to deeper files: longer instruction files reduce adherence. [5]
- Tell agents what memory is for rather than giving rigid rules on how to use it, and store verified rules rather than raw logs: a "record only failures" rule reduced gains. [5]
- Consolidate memory periodically: check notes against transcripts, fix errors, prune bloat, and give each item one writer, because memory drifts. [5]

## Long-running agents
- Use an initializer session to set up a start script, a JSON feature list, a progress file and a first commit: later sessions can then make steady progress, and JSON resists accidental overwriting. [10]
- Have each session do one feature, verify it end to end as a user would, commit, and leave a clean state: this prevents premature "done" claims. [10]
- Store the session as a durable, append-only event log outside the harness, and make harnesses stateless and restartable: crashes become recoverable. [11]
- Keep credentials out of the sandbox where generated code runs, using a vault or proxy with scoped tokens: secrets the agent never sees cannot leak. [9][11]
- Limit the blast radius with deterministic boundaries (sandbox, default-deny network, scoped mounts), not approval prompts: users approved about 93% of prompts. [9]

## Claude Agent SDK and Claude Code subagents
- Choose the surface by who runs the loop: the Agent SDK (Claude Code's loop, tools, hooks and permissions in your process), the client SDK (you write the loop or use the tool runner), Managed Agents (Anthropic hosts the harness and sandbox), or the CLI. [14]
- Use API-key authentication for Agent SDK products, and do not brand them "Claude Code": these are stated product rules. [14]
- Give subagents short, specific descriptions ("use proactively" invites delegation) and put the detail in the body: the body loads only when the subagent runs. [15]
- Restrict each subagent's tools, choose its model and effort per task, and check project agents (`.claude/agents/`) into version control. [15]
- Restate needed rules in the delegation message: a normal subagent sees only that message, while a fork inherits the parent's context. [15]
- Know the limits: nesting goes 3 levels deep by default, up to 20 subagents run at once, and returned results consume the parent's context. [15]

## Sources (all fetched 2026-11-27)
1. https://www.anthropic.com/engineering/building-effective-agents
2. https://www.anthropic.com/engineering/writing-tools-for-agents
3. https://www.anthropic.com/engineering/multi-agent-research-system
4. https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
5. https://www.anthropic.com/engineering/components-of-agent-memory (2026-11-06)
6. https://www.anthropic.com/engineering/harness-design-long-running-apps (2026-03-24)
7. https://www.anthropic.com/engineering/code-execution-with-mcp
8. https://www.anthropic.com/engineering/advanced-tool-use
9. https://www.anthropic.com/engineering/how-we-contain-claude (2026-05-25)
10. https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
11. https://www.anthropic.com/engineering/managed-agents (2026-04-08)
12. https://platform.claude.com/docs/en/build-with-claude/compaction
13. https://www.anthropic.com/engineering (index, for post dates)
14. https://code.claude.com/docs/en/agent-sdk/overview
15. https://code.claude.com/docs/en/sub-agents (partly read)
16. (not reached) https://claude.com/blog/a-harness-for-every-task-dynamic-workflows-in-claude-code: redirected to another domain, so not followed
17. https://code.claude.com/docs/en/mcp
