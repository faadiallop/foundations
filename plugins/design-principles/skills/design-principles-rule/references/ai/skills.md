Last refreshed: 2026-11-27

# Designing Claude Agent Skills

## Changed since last refresh
- First version of this file; there was no earlier refresh to compare against.

## Frontmatter and naming
- Always give `name` and `description`: they are the only metadata loaded at startup and the only basis for discovery. [1][2][5]
- Keep `name` to 64 characters or fewer, using lowercase letters, digits and hyphens, without "anthropic" or "claude": the API and claude.ai validate these rules. [1][2]
- For portable skills, make `name` match the folder, with no leading, trailing or double hyphens, and check it with `skills-ref validate`: the open spec requires this. [5]
- Name by activity, preferably a gerund (`processing-pdfs`), not `helper` or `utils`: distinct names are easier to reference. [1]
- Add optional fields (`license`, `compatibility`, `metadata`, the experimental `allowed-tools`) only when needed: most skills do not need them. [5]
- In Claude Code, start frontmatter on line 1 and make sure the YAML parses: if it does not, the skill loads with no fields and cannot auto-trigger. Unknown fields are silently ignored. [3]

## Descriptions that trigger
- State both what the skill does and when to use it: Claude may choose from 100+ skills on the description alone. [1][2]
- Write in the third person ("Processes Excel files..."): the description is injected into the system prompt. [1]
- Include concrete trigger terms such as file types and the phrases users actually say: vague descriptions do not match. [1][3][5]
- Put all "when to use" information in the description, not the body: the body is read only after the skill has triggered. [7]
- Lean slightly "pushy" by naming related contexts: Claude tends to under-trigger. [7]
- Put the key use case first and stay within budget: Claude Code caps `description` plus `when_to_use` at 1,536 characters, and drops rarely used skills' descriptions when the listing (about 1% of context) overflows. The spec and API cap `description` at 1,024 characters. [1][3][5]
- Avoid `<` and `>` in descriptions: Claude Code shows them as escaped entities. [3]
- If a skill over-triggers, narrow the description or set `disable-model-invocation: true` for manual-only use. [3]

## Writing the body
- Assume Claude is already capable and add only what it lacks: every loaded token competes for context. [1]
- Match how specific you are to how fragile the task is: use prose heuristics where many approaches work, and exact scripts for fragile, ordered steps. [1]
- Give one default approach with an escape hatch, not a menu of options: too many choices confuse. [1]
- Explain the reasons behind rules rather than leaning on all-caps MUST/NEVER: reasoned intent generalises better. [7] (Source [1] notes that firmer wording can fix a rule that keeps being missed.)
- Use consistent terms, avoid time-sensitive statements, and put deprecated material under "Old patterns": dated text goes stale. [1]
- Put the most important instructions near the top: after compaction, Claude Code re-attaches only the first 5,000 tokens of an invoked skill. Rules that must hold every time belong in a hook. [3]

## Progressive disclosure and layout
- Design for three levels: metadata (about 100 tokens, always loaded), the body (under 5k tokens, loaded on trigger), and bundled files (no cost until read). [2][4][5]
- Keep SKILL.md under 500 lines and move the rest into referenced files: this improves performance and lowers recurring cost. [1][3][5][7]
- Keep references one level deep from SKILL.md: nested references tend to be read only in part. [1][5]
- Give long reference files a table of contents: sources put the threshold at over 100 lines [1] or over 300 lines [7].
- Organise references by domain (`reference/finance.md`) so that only the relevant file loads. [1][4][7]
- Use `scripts/` (code to run), `references/` (docs loaded on demand) and `assets/` (templates and data): this is the spec's layout. [5][7]
- Use forward slashes and descriptive file names: backslashes break on Unix. [1]
- In Claude Code, reference bundled files through `${CLAUDE_SKILL_DIR}`: paths then resolve at every install level. [3]

## Bundled scripts
- Prefer prepared scripts for deterministic work: they are more reliable than generated code and save tokens. [1][2][4]
- Say whether Claude should run a script or read it: running it keeps the code out of context. [1][4]
- Handle errors inside scripts and justify every constant: Claude cannot infer values that were never explained. [1]
- Write specific validation error messages, and for batch or destructive work use plan, then validate, then execute: errors are caught before changes land. [1]
- Give multi-step tasks a copyable checklist and a validator feedback loop: clear steps stop Claude skipping checks. [1]
- List dependencies, and respect each runtime: the API has no network and no installs, claude.ai network access varies, and Claude Code should install packages locally. [1][2]
- Refer to MCP tools by fully qualified name (`Server:tool`): this avoids "tool not found" errors. [1]

## Evaluation and iteration
- Build evaluations before writing much: find gaps without the skill, write at least three scenarios, measure a baseline, write minimal instructions, then iterate. [1][4]
- Measure triggering and output quality separately, against a baseline without the skill, in fresh sessions: leftover authoring context hides gaps. [3]
- Iterate with two instances: one helps write the skill, and a fresh one uses it on real tasks. [1][4]
- Watch how Claude navigates (read order, missed links, ignored files): real use shows structural problems. [1][4]
- Test on every model you will deploy (Haiku, Sonnet, Opus): what is enough for Opus may be too thin for Haiku. [1]
- Tune the description against about 20 realistic should-trigger and should-not-trigger queries, including near-misses, with a train/test split: this avoids overfitting. [7]
- Use the `skill-creator` plugin (evals, benchmarks, blind A/B tests, description tuning) and `/skill-doctor` (context cost) in Claude Code. [3][7]

## Security
- Install skills only from trusted sources and audit every bundled file, especially anything that fetches external URLs: skills direct tool use and code execution. [2][4]

## Recent features worth knowing
- Agent Skills became an open standard (agentskills.io) on 2025-12-18. [4][5]
- Claude Code has merged custom commands into skills; `.claude/commands/` still works. New frontmatter: `when_to_use`, `arguments`, `disallowed-tools`, `effort`, `context: fork`, `agent`, `hooks`, `paths`. A `skillOverrides` setting controls visibility. [3]
- Custom skills do not sync between the API, claude.ai and Claude Code. [2]

## Sources (all fetched 2026-11-27)
1. https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
2. https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview
3. https://code.claude.com/docs/en/skills
4. https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills
5. https://agentskills.io/specification
6. https://github.com/anthropics/skills
7. https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/SKILL.md
