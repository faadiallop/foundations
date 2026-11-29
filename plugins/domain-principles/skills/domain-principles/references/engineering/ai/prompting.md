Last refreshed: 2026-11-27

# Designing Prompts, System Prompts, CLAUDE.md and Memory

## Changed since last refresh
- First version of this file; there was no earlier refresh to compare against.
- Repaired on 2026-11-29: the pointer for agent memory design named agents.md, the old name of agent-design.md.

## Clarity and context
- Be clear, direct and specific about format and limits: treat Claude as a brilliant new employee who does not know your norms. [1]
- Ask outright for anything beyond the minimum: current models follow instructions precisely and do not guess at extra scope. [1][5]
- Explain why an instruction matters: Claude generalises from the reason. [1]
- Use numbered steps when order or completeness matters. [1]
- Say what to do, not what to avoid ("write flowing prose", not "no markdown"): positive instructions steer better. [1]
- Match the prompt's style to the output you want: a markdown-heavy prompt produces markdown-heavy output. [1]
- Use action verbs when you want action ("Change this function"): otherwise Claude may only suggest. [1]
- Define success criteria and evals before tuning prompts: you need a way to tell whether a change helped. [2]

## Examples and structure
- Give 3–5 relevant, varied examples wrapped in `<example>` tags: examples are among the most reliable ways to steer format and tone. [1]
- Use consistent, descriptive XML tags (`<instructions>`, `<context>`, `<input>`), nested where content nests: this keeps instructions apart from data. [1]
- Set a role in the system prompt: even one sentence focuses behaviour and tone. [1]

## Long context
- Put long documents (20k+ tokens) at the top and the question at the end: this improved quality by up to 30% in tests. [1]
- Wrap each document in `<document>` with `<source>` and `<document_content>`. [1]
- Ask Claude to quote the relevant passages before answering: this grounds the answer. [1]

## Thinking and effort (current models)
- Use adaptive thinking with the `effort` parameter instead of `budget_tokens`: `budget_tokens` is rejected on Claude 4.7 and later. [1]
- Control thinking depth mainly with effort, not wording, and test levels on your own evals: Opus 5.5 defaults to `medium`. [1][3]
- Prefer general guidance ("think thoroughly") to hand-written step plans: Claude's own reasoning often does better. [1]
- Use a manual chain of thought only when thinking is off, and read thinking blocks rather than asking for reasoning in the reply: some models refuse to write out reasoning. [1][3]
- Drop verification instructions carried over from older models on Opus 5+: it already over-verifies. [1]

## Calibrating for current models
- Soften aggressive wording ("CRITICAL: You MUST..." becomes "Use this tool when..."): newer models follow the system prompt closely and over-trigger. [1]
- Remove "anti-laziness" prompts carried over from older models: Claude 4.6+ is already proactive. [1]
- Do not prefill the assistant turn: it is rejected from Claude 4.6 onward; use structured outputs or direct instructions. [1]
- Name the actions that need confirmation (destructive, hard to reverse, visible to others): otherwise models may take them. [1]
- Add "avoid over-engineering" and "do not hard-code to pass tests" when needed. [1]
- In long agentic tasks, tell Claude when context will be compacted, and keep state in JSON, progress notes and git: work then carries across context windows. [1]
- Wrap user-pasted text in tags (e.g. `<pasted_content>`) and explain them in the system prompt: this makes Opus 5.5 robust against hidden instructions. [3]

## CLAUDE.md
- Write down only what Claude cannot learn from the repo: every line costs attention on every task. [5]
- Add a line when Claude repeats a mistake or you repeat a correction: CLAUDE.md is for what you would otherwise re-explain. [4][5]
- Keep each CLAUDE.md under 200 lines: longer files cost context and reduce adherence. [4][5]
- Write rules that can be checked ("Run `npm test` before committing", not "test your changes"): concrete rules are followed more consistently. [4]
- Group lines under headings and remove contradictions (`/doctor prompt-audit` helps): with conflicting rules Claude may follow either. [4][5]
- Know the locations: managed policy, then `~/.claude/CLAUDE.md`, then the project's `CLAUDE.md`, then `CLAUDE.local.md` (gitignored). They are combined, not overridden, and more specific files load later. [4]
- Use `@path` imports only to organise: they do not cut context cost, and they go at most four levels deep. [4]
- Move rules for one part of the codebase into `.claude/rules/*.md` with `paths:` frontmatter, and multi-step procedures into skills: they load only when relevant. [4][5]
- Put maintainer notes in `<!-- -->` comments: they are stripped and cost no tokens. [4]
- If emphasis ("IMPORTANT") is not working, use a hook or deny rule instead: CLAUDE.md is context, not enforcement. [4][5]
- Claude Code also reads `AGENTS.md` natively (v2.1.277+). [4]

## Auto memory
- Keep `MEMORY.md` as a short index: only its first 200 lines or 25KB load, and topic files are read on demand. [4]
- Use the memory types user, feedback, project and reference; memory is local to the machine. [4]
- For agent memory design in general, see agent-design.md (consolidation, verified rules, one writer per item).

## Sources (all fetched 2026-11-27)
1. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices
2. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview
3. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5
4. https://code.claude.com/docs/en/memory
5. https://code.claude.com/docs/en/best-practices (the old anthropic.com/engineering/claude-code-best-practices post now redirects here)
