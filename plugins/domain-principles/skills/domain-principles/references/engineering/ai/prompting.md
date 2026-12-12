Last refreshed: 2026-12-12

Seats: Anthropic; OpenAI; Google

# Designing Prompts, System Prompts, CLAUDE.md and Memory

Scope: prompts and system prompts for language models, the instruction files a coding agent loads (CLAUDE.md, AGENTS.md, path-scoped rules), and the memory it keeps between sessions. Scale it to the work: a one-off prompt needs a clear task and, where format matters, an example; a production system prompt also needs evals, version control and a look at cost. Each point ends with who holds it: two or more seats make a rule; one witness is marked; a fact about one vendor's models or tools comes from that vendor's own documents and is marked as its platform. The seats are the prompting guidance of Anthropic, OpenAI and Google. Agent and subagent design, and agent memory in general (consolidation, verified rules, one writer per item), are in agent-design.md; tool definitions are in mcp.md; model choice and API use are in llm-apps.md.

## Clarity and context
- Be clear, direct and specific about the task, the output and its limits, as to a capable newcomer who does not know your norms. Reason: what a colleague with no context would misread, the model misreads too. (Anthropic, OpenAI, Google)
- State the goal behind the task and who the output is for, not only the steps. Reason: the model generalises from the purpose to cases the instructions do not name. (Anthropic, OpenAI, Google)
- Give the task the information it needs (documents, policies, the user's history) rather than assume the model has it. Reason: missing context yields generic or wrong answers. (Anthropic, OpenAI, Google)
- Replace vague words with measurable limits ("three sentences or fewer", not "brief"). Reason: a subjective qualifier leaves the model to guess. (Anthropic, OpenAI, Google)
- Ask outright for any scope beyond the minimum ("go beyond the basics"). Reason: current models read a request conservatively and build the smallest thing that satisfies it. (one witness: Anthropic)
- Use numbered steps when order or completeness matters. Reason: steps make the sequence plain. (Anthropic, Google)
- Say what to do rather than what to avoid ("write flowing prose", not "no markdown"). Reason: a positive instruction steers more reliably. (Anthropic, Google)
- Match the prompt's own style to the output wanted. Reason: a markdown-heavy prompt draws markdown-heavy output. (one witness: Anthropic)
- Use action verbs when you want action ("Change this function", not "Can you suggest changes"). Reason: asked to suggest, the model may only suggest. (one witness: Anthropic)
- Say what to do when data is missing or the answer is unknown, and give leave to say "I don't know". Reason: a model allowed to admit uncertainty invents less. (Anthropic, Google)

## Examples and structure
- Put lasting rules, role, tone and format in the system (developer) message, and the task's input in the user turn. Reason: system instructions hold across every turn and outside the user's reach. (Anthropic, OpenAI, Google)
- Set a role or identity in the system prompt. Reason: a role focuses behaviour and tone. (Anthropic, OpenAI, Google)
- Organise a long prompt into labelled sections (role and goal, instructions, examples, context, output format), marked by XML tags or Markdown headers. Reason: clear boundaries keep instructions apart from data. (Anthropic, OpenAI, Google)
- Use consistent, descriptive tag names, nested where the content nests, and give each document its own tag with its source as metadata. Reason: the instructions can then refer to each part by name. (Anthropic, OpenAI)
- Give examples where format, tone or a complex task needs them: relevant, varied, and marked off from the instructions (see Rulings). Reason: examples steer format and tone more reliably than description. (Anthropic, OpenAI, Google)
- Make every example agree with the instructions, and never let examples stand without instructions. Reason: the model copies unintended patterns, and a mismatch between the two gives poor results. (OpenAI, Google)
- Prefer a few canonical examples to a long list of edge-case rules. Reason: examples show the behaviour in fewer tokens than rules that try to name every case. (one witness: Anthropic)
- In worked examples, show the method before the answer. Reason: an example that answers first teaches the model to answer before it reasons. (Anthropic, Google)
- For output that code will read, use a standard format (JSON, XML, YAML) and hold it with structured outputs or a schema. Reason: a parser needs a known format, and a schema keeps the model to it. (Anthropic, Google)
- Remove redundant, irrelevant and conflicting instructions. Reason: a repeated rule adds nothing, and of two conflicting rules the model may follow either. (Anthropic, Google)
- Drop emotional appeals, threats and capital-letter emphasis ("CRITICAL: You MUST"); state the rule plainly. Reason: current models follow plain wording, and pressure makes them over-apply a rule or do worse. (Anthropic, Google)

## Long context
- Put long documents (20k+ tokens) above the instructions and the question, then test the order on your own evals (see Rulings). Reason: in Anthropic's tests a question at the end improved quality by up to 30%. (Anthropic, Google)
- Ground answers over supplied documents in those documents, and have the model say when they do not hold the answer. Reason: an answer kept to the given text invents less. (Anthropic, Google)
- For long documents, ask the model to quote the relevant passages before it answers, and to drop any claim no quote supports. Reason: quoting first focuses it on the text that matters. (one witness: Anthropic)

## Thinking and effort (current models)
- With a model that thinks before answering, control depth with its effort or thinking-level setting, not with words like "think step by step". Reason: the setting is the control, and such phrases add little or hinder. (Anthropic, OpenAI, Google)
- Start with general guidance and a clear goal, and add explicit steps only where results fall short. Reason: the model's own reasoning often beats a hand-written plan. (Anthropic, OpenAI, Google)
- Ask for written step-by-step reasoning only when built-in thinking is off, with the answer in its own tags or field. Reason: the reasoning then helps without mixing into the answer. (Anthropic, Google)
- Ask the model to check its answer against stated criteria before it finishes. Reason: a self-check catches errors, most of all in code and maths. (Anthropic, Google)
- When a prompt fails, read the model's thinking and fix the step it misread. Reason: the thought process shows where the prompt went wrong. (Anthropic, Google)
- On Claude 4.6 and later, use adaptive thinking with the effort setting; `budget_tokens` returns an error on Claude 4.7 and later. (platform: Anthropic)
- Claude Opus 5.5 always thinks and defaults to medium effort: test levels on your own evals rather than carry one over, and lower effort first to get less thinking. (platform: Anthropic)
- Do not ask current Claude models to write their reasoning into the reply; read summarized thinking blocks instead, since such a request may be refused. (platform: Anthropic)
- On Gemini 4 models, set `thinking_level`; custom temperature, top-p and top-k values are ignored. (platform: Google)

## Calibrating for current models
- When moving to a newer model, remove instructions written for older ones one at a time and compare each change on the same tasks. Reason: anti-laziness, extra-thoroughness and emphasis lines now cause over-triggering and over-work. (Anthropic, OpenAI, Google)
- On Claude Opus 5, remove carried-over instructions to verify the work. Reason: it verifies well unprompted, and such lines cause over-verification. (platform: Anthropic)
- Do not prefill the assistant turn on Claude 4.6 and later, where it returns an error; use structured outputs or a direct instruction. (platform: Anthropic)
- Name the actions that need confirmation: destructive, hard to reverse, or visible to others. Reason: without guidance a model may take them. (one witness: Anthropic)
- Add "avoid over-engineering" and "do not hard-code to pass tests" where a model shows those habits. Reason: models may add unrequested abstractions or fit a solution to the tests. (one witness: Anthropic)

## Agents and long tasks
- For agentic work, state the result wanted, how to verify it, and which decisions the model may make alone. Reason: a run without a check stops when the work looks done, not when it is. (Anthropic, OpenAI)
- Keep the task's parts in a checklist or task-list tool, and keep state outside the context window: structured files for status, notes for progress, git for checkpoints. Reason: work then carries across turns and context windows without missed steps. (Anthropic, OpenAI)
- Where users see progress updates, say how often to give them and what they should report. Reason: the default pace may be too quiet or too busy for the application. (Anthropic, OpenAI)
- In a harness that compacts context, tell the model so. Reason: otherwise it may wrap up early as the context fills. (one witness: Anthropic)
- Chain prompts only when you must inspect or control an intermediate step, or when one prompt fails at several distinct tasks (see Rulings). Reason: a chain lets each step be checked and debugged alone, but most multistep work fits one call. (Anthropic, Google)

## Untrusted input and secrets
- Mark text from users, documents and tools that is inserted into a prompt, and tell the model it may hold instructions the user did not write. Reason: unmarked, such instructions can be followed as if they were yours. (Anthropic, Google)
- On Claude Opus 5.5, wrap each pasted block in `<pasted_content>` tags carrying one random ID, explained in the system prompt; the tags can be imitated, so keep other defences too. (platform: Anthropic)
- Keep secrets out of system prompts, and screen output for leaks rather than build complex leak-proofing into the prompt. Reason: no prompt fully prevents leaks or jailbreaks, and heavy leak-proofing degrades the task. (Anthropic, Google)

## Testing prompts
- Define measurable success criteria and a way to test against them before tuning a prompt. Reason: without a measure you cannot tell whether a change helped. (Anthropic, OpenAI, Google)
- Test on representative cases, edge cases included, and rerun them on every prompt change before it ships. Reason: a prompt that worked on one case may not generalise. (Anthropic, OpenAI, Google)
- Re-test prompts on your evals whenever the model changes. Reason: techniques and settings measured on one model do not carry over unchanged. (Anthropic, OpenAI)
- Pin production applications to a dated model snapshot. Reason: behaviour then stays fixed until you choose to move. (one witness: OpenAI)
- Keep production prompts in version control beside the code they serve, with typed inputs, review and tests. Reason: prompt changes then ship, compare and roll back like code. (one witness: OpenAI)

## CLAUDE.md
- Write down only what Claude cannot learn from the repo or would rediscover every session: exact test and build commands, misleading code, decisions made outside the repo. Reason: every line loads into every session and costs attention on every task. (platform: Anthropic)
- Add a line when Claude repeats a mistake or you repeat a correction. Reason: CLAUDE.md holds what you would otherwise re-explain. (platform: Anthropic)
- Keep each CLAUDE.md under 200 lines. Reason: longer files cost context and reduce adherence. (platform: Anthropic)
- Write rules concrete enough to check ("Run `npm test` before committing", not "test your changes"). Reason: concrete rules are followed more consistently. (Anthropic, Google)
- Group lines under headings, and run `/doctor prompt-audit` (v2.1.283+) to find outdated, broken or conflicting instructions. Reason: Claude follows organised sections more easily, and of two conflicting rules may pick either. (platform: Anthropic)
- Know the load order: managed policy, then the user file in the home folder, then the project's CLAUDE.md, then CLAUDE.local.md (gitignored). Files are combined, not overridden; those nearer the working directory are read last; subdirectory files load when Claude works there. (platform: Anthropic)
- CLAUDE.md arrives as a user message after the system prompt and is not enforced: put a rule that must hold every time in a hook, deny rule or managed setting. Reason: emphasis such as "IMPORTANT" does not turn guidance into enforcement. (platform: Anthropic)
- Use `@path` imports only to organise: imported files load with the file that imports them, at most four levels deep. (platform: Anthropic)
- Move rules for one part of the codebase into rule files under `.claude/rules` with `paths:` frontmatter, and multi-step procedures into skills. Reason: they load only when relevant. (platform: Anthropic)
- Put maintainer notes in block-level HTML comments (`<!-- -->`): they are stripped before loading and cost no tokens. (platform: Anthropic)
- By default Claude Code (v2.1.277+) reads AGENTS.md only where no CLAUDE.md or CLAUDE.local.md sits in the working directory or above it; to share one file with other tools, import it with `@AGENTS.md` from a CLAUDE.md. (platform: Anthropic)
- Keep instructions that must outlast `/compact` in the project-root CLAUDE.md, which is re-read after compaction; instructions given only in conversation can be lost. (platform: Anthropic)

## Auto memory
- Keep MEMORY.md a short index, one line per memory: only its first 200 lines or 25KB load at session start, and topic files are read on demand. (platform: Anthropic)
- Auto memory saves four types (user, feedback, project, reference), skips what the code or CLAUDE.md already says, and is local to the machine, shared by every worktree of one repository. (platform: Anthropic)
- Put a team rule in CLAUDE.md ("add this to CLAUDE.md"), not auto memory ("remember this"). Reason: CLAUDE.md is shared through version control; auto memory stays on one machine. (platform: Anthropic)

## Reducing cost without losing quality
- Put stable content (system prompt, tools, examples, long documents) first and the changing input last, and keep the conversation history append-only. Reason: prompt caches match only an unchanged prefix, so a change near the top re-bills all that follows. (Anthropic, OpenAI, Google)
- Keep prompts and instruction files to what the task needs. Reason: every token is paid on every call and thins the model's attention. (Anthropic, Google)
- To cut thinking, lower the effort level before adding prompt text, and keep the highest levels for work where a gain was measured. Reason: the setting cuts cost and latency more reliably than wording. (one witness: Anthropic)

## Rulings
- Number of examples: Anthropic advises three to five; OpenAI says try none first on reasoning models; Google says experiment, since too many overfit. Ruled: add examples when format, tone or a complex task needs them, start from three to five, and tune the count on evals. Ground: step 3, two seats make examples conditional; step 4, fewer examples cost fewer tokens where they meet the bar.
- Where long context goes: Anthropic puts long documents above the question (up to 30% better in its tests); Google suggests files before instructions; OpenAI places context near the end of the developer message. Ruled: long documents first, instructions and question last, then test the order. Ground: step 3, two against one.
- Chaining prompts: Google splits a prompt that asks for several distinct tasks; Anthropic says the model handles most multistep work in one call and chains to inspect intermediate outputs or enforce a pipeline. Ruled: one prompt by default; chain to inspect or control a step, or when one prompt fails at several tasks on your evals. Ground: step 4, the lower cost that still meets the quality bar.

## Changed since last refresh
- Rebuilt on three seats chosen by an agent, none locked: Anthropic, OpenAI and Google, through their own prompting guides, read in full on 2026-12-12. Every point names who holds it; the bracketed source numbers are gone. "Sources (all fetched 2026-11-27)" is now "Sources", with a fetch date on each line.
- Headings kept: Clarity and context; Examples and structure; Long context; Thinking and effort (current models); Calibrating for current models; CLAUDE.md; Auto memory. New: Agents and long tasks; Untrusted input and secrets; Testing prompts; Reducing cost without losing quality; Rulings. The evals point moved from "Clarity and context" to "Testing prompts", and the long-task state point from "Calibrating for current models" to "Agents and long tasks".
- New points, mostly from OpenAI and Google: purpose and audience, missing data, examples that agree with the instructions, method before answer in examples, standard output formats, removing redundant and pressure wording, reading the thinking, checklists and progress updates, marking untrusted input, secrets out of system prompts, snapshot pinning, prompts under version control, cache-friendly order. Three rulings.
- Corrected from the pages: the verification point applies to Claude Opus 5, not "Opus 5+"; Claude Code reads AGENTS.md only where no CLAUDE.md is found; CLAUDE.md is delivered as a user message; prompt-audit needs v2.1.283; what survives compaction.
- No point was dropped. The pointer to agent-design.md moved into the scope paragraph.
- Challenge: OpenAI against Microsoft (its Azure OpenAI prompt engineering pages). Scripture, Fruit and Reasons all found for OpenAI, so OpenAI stays.
- Why each seat sits: Anthropic, as owner of the models most of this file serves, with measured findings behind its advice; OpenAI, on its reasons (each technique tied to the model type it fits) after the challenge; Google, on its reasons (its prompt checklist names the harm each fault causes), not yet challenged.
- Not reached: ai.google.dev (it redirects to aistudio.google.com, which was refused), OpenAI's Codex pages on learn.chatgpt.com (refused), and docs.aws.amazon.com (refused, tried for the challenge). No point rests on them.

## Sources
1. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices (fetched 2026-12-12)
2. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview (fetched 2026-12-12)
3. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5 (fetched 2026-12-12)
4. https://platform.claude.com/docs/en/test-and-evaluate/develop-tests (fetched 2026-12-12)
5. https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations (fetched 2026-12-12)
6. https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-prompt-leak (fetched 2026-12-12)
7. https://www.anthropic.com/research/effective-context-engineering-for-ai-agents (fetched 2026-12-12)
8. https://code.claude.com/docs/en/memory (fetched 2026-12-12)
9. https://code.claude.com/docs/en/best-practices (fetched 2026-12-12)
10. https://developers.openai.com/api/docs/guides/prompt-engineering (fetched 2026-12-12)
11. https://developers.openai.com/api/docs/guides/prompting (fetched 2026-12-12)
12. https://developers.openai.com/api/docs/guides/reasoning-best-practices (fetched 2026-12-12)
13. https://developers.openai.com/api/docs/guides/latest-model (fetched 2026-12-12)
14. https://developers.openai.com/api/docs/guides/prompt-caching (fetched 2026-12-12)
15. https://docs.cloud.google.com/gemini/platform/models/prompts/prompt-design-strategies (fetched 2026-12-12)
16. https://docs.cloud.google.com/gemini/platform/models/prompts/introduction-prompt-design (fetched 2026-12-12)
17. https://docs.cloud.google.com/gemini/platform/models/prompts/clear-instructions (fetched 2026-12-12)
18. https://docs.cloud.google.com/gemini/platform/models/prompts/few-shot-examples (fetched 2026-12-12)
19. https://docs.cloud.google.com/gemini/platform/models/prompts/contextual-information (fetched 2026-12-12)
20. https://docs.cloud.google.com/gemini/platform/models/prompts/structure-prompts (fetched 2026-12-12)
21. https://docs.cloud.google.com/gemini/platform/models/prompts/system-instruction-introduction (fetched 2026-12-12)
22. https://docs.cloud.google.com/gemini/platform/models/prompts/system-instructions (fetched 2026-12-12)
23. https://docs.cloud.google.com/gemini/platform/models/prompts/explain-reasoning (fetched 2026-12-12)
24. https://docs.cloud.google.com/gemini/platform/models/prompts/break-down-prompts (fetched 2026-12-12)
25. https://docs.cloud.google.com/gemini/platform/models/prompts/prompt-iteration (fetched 2026-12-12)
26. https://docs.cloud.google.com/gemini/platform/models/capabilities/thinking/prompting-guide (fetched 2026-12-12)
27. https://docs.cloud.google.com/gemini/platform/models/start/get-started-with-gemini-4 (fetched 2026-12-12)
