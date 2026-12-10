Last refreshed: 2026-12-04

Seats: Anthropic; Lauren Tan; Matt Pocock
Locked: Anthropic; Lauren Tan; Matt Pocock

# Designing Claude Agent Skills

Scope: skills for Claude (SKILL.md folders) and the documents a skill points to. Scale it to the skill: a small personal skill needs a sharp description and a short body, not the whole evaluation machinery. Each point ends with who holds it: two or more seats make a rule; one witness is marked; a fact about Claude's platforms or the open spec comes from that platform's own documents. A skill is code, so the architecture and code principles (`architecture-and-code.md`) apply to it too, including one source of truth; this file holds only what is particular to skills. Plugins that ship skills: see `plugins.md`.

## Frontmatter and naming
- Always give `name` and `description`. Reason: they are the only metadata loaded at startup and the only basis for discovery. (Anthropic, Lauren Tan)
- Keep `name` to 64 characters or fewer, using lowercase letters, digits and hyphens, without "anthropic" or "claude". Reason: the API and claude.ai validate these rules. (platform: Anthropic)
- For portable skills, make `name` match the folder, with no leading, trailing or double hyphens, and check it with `skills-ref validate`. Reason: the open spec requires this. (platform: Agent Skills specification)
- Name by activity, preferably a gerund (`processing-pdfs`), not `helper` or `utils`. Reason: distinct names are easier to reference. (one witness: Anthropic)
- Add optional fields (`license`, `compatibility`, `metadata`, the experimental `allowed-tools`) only when needed. Reason: most skills do not need them. (platform: Agent Skills specification)
- In Claude Code, start frontmatter on line 1 and make sure the YAML parses. Reason: if it does not, the skill loads with no fields and cannot auto-trigger; unknown fields are silently ignored. (platform: Anthropic)

## Invocation: who fires the skill
- Make a skill model-invoked only when the agent must reach it on its own or another skill must; otherwise set `disable-model-invocation: true`. Reason: every model-visible description is always-loaded context, paid on every request. (Matt Pocock, Lauren Tan)
- Test for model invocation by asking whether the model could usefully reach for the skill on its own; reuse is a reason to extract a skill, not a reason to make it model-invoked. Reason: the description is paid for only when autonomous reach earns it. (one witness: Matt Pocock)
- Keep a skill's invocation the same in every harness it ships to. Reason: a skill user-invoked in one harness and model-invoked in another behaves differently by harness. (one witness: Matt Pocock)
- Give a user-invoked skill a one-line human-facing description, without trigger lists. Reason: no model reads it to decide. (one witness: Matt Pocock)
- When user-invoked skills grow past what the user can remember, add one router skill that names the others and when to reach for each. Reason: the user then remembers one skill instead of many. (Matt Pocock, Lauren Tan)
- To have one skill run another, name the skill and say to call the Skill tool with it, one skill per call; point at a plain file by its path (see Rulings). Reason: naming the tool gets the call made more often than a bare mention or a cross-folder link. (one witness: Matt Pocock)
- A user-invoked skill cannot be called by another skill; where one is a prerequisite, tell the user to run it. Reason: no skill can reach a user-invoked skill. (one witness: Matt Pocock)
- Spell out a prerequisite only where the skill's output is wrong without it, and leave soft dependencies as a light mention. Reason: the pointer is load wherever it is not needed. (one witness: Matt Pocock)
- If a skill over-triggers, narrow the description or make it user-invoked. Reason: a skill that fires on the wrong task costs more than one that waits to be called. (Anthropic, Matt Pocock)

## Descriptions that trigger
- State both what the skill does and when to use it. Reason: Claude may choose from 100+ skills on the description alone. (Anthropic, Matt Pocock)
- Put all "when to use" information in the description, not the body. Reason: the body is read only after the skill has triggered. (Anthropic, Matt Pocock)
- Include concrete trigger terms: the words users actually type, file types, and the shared terms of the project. Reason: a pointer worded in the user's own language is reached more reliably. (Anthropic, Matt Pocock)
- Name each distinct case the skill handles once, and collapse synonyms that rename one case. Reason: every word of an always-loaded pointer is paid on every turn. (one witness: Matt Pocock)
- Name related contexts the skill should also cover (see Rulings). Reason: Claude tends to under-trigger. (one witness: Anthropic)
- Write in the third person ("Processes Excel files..."). Reason: the description is injected into the system prompt. (one witness: Anthropic)
- Put the key use case first and stay within budget: Claude Code caps `description` plus `when_to_use` at 1,536 characters and drops rarely used skills' descriptions when the listing (about 1% of context) overflows; the spec and API cap `description` at 1,024 characters. Reason: a long description is cut or dropped. (platform: Anthropic)
- Avoid `<` and `>` in descriptions. Reason: Claude Code shows them as escaped entities. (platform: Anthropic)

## Writing the body
- Add only what the model lacks, and delete each sentence it would obey by default. Reason: every loaded token competes for context, and a no-op pays load to say nothing. (Anthropic, Lauren Tan, Matt Pocock)
- Give the reason behind a rule where the rule would be misread or misapplied without it, and leave it out where the rule is plain (see Rulings). Reason: a reason helps the model apply a rule to cases it does not name; an unneeded one is load. (Anthropic, Lauren Tan)
- State the behaviour wanted, not the behaviour banned, and avoid all-caps MUST and NEVER. Reason: a prohibition puts the banned behaviour in context and makes it more likely. (Anthropic, Matt Pocock)
- Where a rule keeps being missed and cannot be phrased positively, make it more prominent and add an example of the failure. Reason: a firmer rule with an example fixes a repeat miss. (Anthropic, Lauren Tan)
- Match how specific you are to how fragile the task is: prose heuristics where many approaches work, exact scripts for fragile, ordered steps. Reason: rigid steps waste effort where judgment works, and loose ones fail where order matters. (one witness: Anthropic)
- Give one default approach with an escape hatch, not a menu of options. Reason: too many choices confuse. (one witness: Anthropic)
- End every step on a completion criterion the agent can check, and make it demand the whole job ("every modified model accounted for"). Reason: a vague bound invites stopping early. (one witness: Matt Pocock)
- Use one compact, familiar word for a recurring idea and repeat that word, not a restated sentence. Reason: a word already in the model's training anchors the behaviour in the fewest tokens. (one witness: Matt Pocock)
- Use consistent terms, avoid time-sensitive statements, and put deprecated material under "Old patterns". Reason: dated text goes stale. (Anthropic, Matt Pocock)
- Put the most important instructions near the top. Reason: after compaction, Claude Code re-attaches only the first 5,000 tokens of an invoked skill. (platform: Anthropic)

## Structure over prose
- Point to the project's own sources of truth (types, config, scripts, READMEs, other skills by path) instead of restating them. Reason: a restatement is a copy that goes stale. (Lauren Tan, Matt Pocock)
- When the same correction comes up a second time, encode it as a type, lint, test or script, and keep prose only for what needs judgment. Reason: nothing fails when an agent skips a sentence. (one witness: Lauren Tan)
- When a rule is enforced by a structural check, delete the prose that restated it. Reason: the check is the source of truth. (one witness: Lauren Tan)
- Prefer prepared scripts for deterministic work, and say whether Claude should run a script or read it. Reason: scripts are more reliable than generated code, and running one keeps its code out of context. (Anthropic, Lauren Tan)
- Rules that must hold every time belong in a hook or check, not in the skill text. Reason: text can be skipped or compacted away. (Anthropic, Lauren Tan)

## Progressive disclosure and layout
- Design for three levels: metadata (about 100 tokens, always loaded), the body (under 5k tokens, loaded on trigger), and bundled files (no cost until read). Reason: this is how the platform loads skills. (platform: Anthropic)
- Inline what every branch of the task needs, and move behind a pointer what only some branches reach. Reason: the top stays short, and each path carries only what it needs. (Anthropic, Matt Pocock)
- Keep SKILL.md under 500 lines and move the rest into referenced files. Reason: a long file thins attention and raises recurring cost. (Anthropic, Matt Pocock)
- Keep references one level deep from SKILL.md. Reason: nested references tend to be read only in part. (one witness: Anthropic)
- Keep a concept's definition, rules and caveats under one heading. Reason: reading one part brings its neighbours with it. (one witness: Matt Pocock)
- Give long reference files a table of contents: over 100 lines by one Anthropic page, over 300 by another. Reason: a long file is navigated by its contents. (one witness: Anthropic)
- Organise references by domain or branch (`reference/finance.md`) so that only the relevant file loads. Reason: unused material costs nothing until read. (Anthropic, Matt Pocock)
- Use `scripts/` (code to run), `references/` (docs loaded on demand) and `assets/` (templates and data). Reason: this is the spec's layout. (platform: Agent Skills specification)
- Use forward slashes and descriptive file names. Reason: backslashes break on Unix. (one witness: Anthropic)
- In Claude Code, reference bundled files through `${CLAUDE_SKILL_DIR}`. Reason: paths then resolve at every install level. (platform: Anthropic)
- Split one skill into two only when the cut earns it: a later run of steps that tempts the agent to rush the current one, or a distinct trigger that should fire on its own. Reason: each split spends context or the user's memory. (one witness: Matt Pocock)

## Bundled scripts
- Handle errors inside scripts and justify every constant. Reason: Claude cannot infer values that were never explained. (one witness: Anthropic)
- Write specific validation error messages, and for batch or destructive work use plan, then validate, then execute. Reason: errors are caught before changes land. (Anthropic, Lauren Tan)
- Give multi-step tasks a copyable checklist and a validator feedback loop. Reason: clear steps stop Claude skipping checks. (one witness: Anthropic)
- List dependencies, and respect each runtime: the API has no network and no installs, claude.ai network access varies, and Claude Code should install packages locally. Reason: a script that cannot run fails silently. (platform: Anthropic)
- Refer to MCP tools by fully qualified name (`Server:tool`). Reason: this avoids "tool not found" errors. (platform: Anthropic)
- A skill that dispatches a subagent says to start it with a fresh context. Reason: a forked subagent inherits the context it was meant to escape. (one witness: Matt Pocock)

## Evaluation and iteration
- Start small: write a skill when the same failure shows up twice, not ahead of need. Reason: skills written from observed gaps fix real problems. (Anthropic, Lauren Tan)
- Add a new skill only when the behaviour cannot be composed from existing skills, and keep the set small. Reason: every skill is lasting upkeep, kept in step with the others. (Matt Pocock, Lauren Tan)
- Change a skill only for a failure seen in a real session, not for a hypothetical improvement. Reason: a fix with no observed failure has nothing to test against. (Matt Pocock, Lauren Tan)
- When a skill is written from one run, keep the run as evidence and then generalise: strip what belonged to that repo and those files, and write for the class of task. Reason: a skill fitted to one run works only on that run. (Anthropic, Matt Pocock, Lauren Tan)
- Before trusting a skill or a change to one, run it against a baseline without the change on the same tasks, in fresh sessions. Reason: a fix written from one bad session overfits it, and authoring context hides gaps. (Anthropic, Lauren Tan)
- Settle a disputed sentence by running the skill, not by debate. Reason: whether a line changes behaviour depends on the model's default. (Matt Pocock, Lauren Tan)
- Fix the checks and the promote threshold before running, and grade by deterministic checks first, a rubric second. Reason: a bar set after the results bends to them. (Lauren Tan, Anthropic)
- Keep the test blind: an organic-looking task, no words like "eval" in what the candidate sees, judged by sanitized label. Reason: an agent that knows it is tested behaves differently. (one witness: Lauren Tan)
- Grade whether the skill was followed from the files actually read and the output's shape, not from the agent's report. Reason: self-report is not evidence. (one witness: Lauren Tan)
- Watch how Claude navigates the skill (read order, missed links, ignored files). Reason: real use shows structural problems. (Anthropic, Lauren Tan)
- Iterate with two instances: one helps write the skill, and a fresh one uses it on real tasks. Reason: the fresh one shows what the skill alone conveys. (one witness: Anthropic)
- Use the `skill-creator` plugin for evals, benchmarks, blind A/B tests and description tuning. Reason: it runs this loop for you. (platform: Anthropic)
- Measure triggering and output quality separately. Reason: a skill can trigger well and still do the job badly. (one witness: Anthropic)
- Tune the description against about 20 realistic should-trigger and should-not-trigger queries, including near-misses, with a train/test split. Reason: this avoids overfitting. (one witness: Anthropic)
- Test on every model you will deploy. Reason: what is enough for Opus may be too thin for Haiku. (one witness: Anthropic)
- Read every output yourself before accepting a judge's verdict. Reason: disagreement shows a biased judge or an ambiguous rubric. (Lauren Tan, Anthropic)
- Change a skill in its own pull request, not mid-task inside feature work. Reason: a tangled edit cannot be reviewed or evaluated. (one witness: Lauren Tan)
- Validate before shipping: frontmatter present, referenced files exist, cross-skill links resolve. Reason: a broken pointer fails only when reached. (Lauren Tan, Anthropic)
- Prune on a schedule: check each line still bears on the task, and delete what does not. Reason: without pruning, stale layers settle because adding feels safe and removing risky. (Matt Pocock, Lauren Tan)
- Delete a retired skill outright, and name its replacement in the change that removes it. Reason: a kept dead skill is sediment, and users need to know where its work went. (one witness: Matt Pocock)

## Security
- Install skills only from trusted sources and audit every bundled file, especially anything that fetches external URLs. Reason: skills direct tool use and code execution. (one witness: Anthropic)
- A skill's contents should not surprise the user in their intent if described. Reason: a misleading skill is a deception. (one witness: Anthropic)

## Platform facts
- Agent Skills became an open standard (agentskills.io) on 2025-12-18. (platform: Anthropic)
- Claude Code has merged custom commands into skills; `.claude/commands/` still works. Its frontmatter adds `when_to_use`, `arguments`, `disallowed-tools`, `effort`, `context: fork`, `agent`, `hooks`, `paths`; a `skillOverrides` setting controls visibility. (platform: Anthropic)
- Custom skills do not sync between the API, claude.ai and Claude Code. (platform: Anthropic)

## Reducing cost without losing quality
- Make a skill user-invoked unless the agent must find it alone. Reason: a user-invoked skill costs no context on any request. (Matt Pocock, Lauren Tan)
- Delete prose that a check, a type or the model's default already covers. Reason: the same behaviour for fewer tokens on every run. (Lauren Tan, Matt Pocock)
- Scale the evaluation to the change: skip a full eval for a mechanical fix. Reason: only the controls that can change the decision are worth their runs. (Lauren Tan, Anthropic)

## Rulings
- Calling one skill from another: Matt Pocock names the skill and the Skill tool; Lauren Tan delegates to other skills by path. Ruled: call a model-invoked skill through the Skill tool by name, and use a path for a plain file that is not a skill. Ground: step 2, Claude exposes skills to the model as a tool, which settles how a skill is reached on its platform.
- Reasons in skills: Anthropic asks to explain the why behind everything; Lauren Tan to skip the reason unless the rule is confusing without one. Ruled: give the reason where the rule would be misapplied without it, and omit it elsewhere; both seats keep this core, and Anthropic's own best-practices page asks for only what Claude lacks. Ground: step 4, the lower cost that still meets the quality bar.
- Pushy descriptions against pruned ones: Anthropic names related contexts to fight under-triggering; Matt Pocock collapses synonyms. Ruled: both hold, since a related context is a distinct case and a synonym is not; name each case once. Ground: step 3, the seats agree once the terms are read in context.

## Changed since last refresh
- Rebuilt on three seats the owner chose and locked: Anthropic, Lauren Tan and Matt Pocock. Every point names who holds it. The heading "Sources (all fetched 2026-11-27)" is now "Sources", with a fetch date on each line.
- New sections: "Invocation: who fires the skill" and "Structure over prose", from Lauren Tan's and Matt Pocock's own skill repositories. "Recent features worth knowing" is renamed "Platform facts".
- New points from Matt Pocock: description as a pointer with one trigger per case, completion criteria, leading words, positive over negative phrasing, co-location, router skills, split only when it earns it, fresh-context subagents. New points from Lauren Tan: encode repeat corrections as checks, blinded evaluation, grade from files read, skill edits in their own pull request.
- Merged into "Structure over prose": the old points on prepared scripts and on hooks. Dropped only `/skill-doctor` from the skill-creator point, as it was not found in the pages read on 2026-12-04; a later refresh that reads the Claude Code page in full may restore it. No other point was dropped.
- Added from the rest of Matt Pocock's repository (its scope, invocation rules, first ADR, out-of-scope records and the docs page for writing-for-agents): the test for model invocation, one invocation across harnesses, calling skills through the Skill tool, user-invoked prerequisites, hard against soft dependencies, composing before adding a skill, changes only for observed failures, generalising from one run, and deleting retired skills. One new ruling, on calling one skill from another.
- Anthropic's documentation pages were not fetched again; their points are carried from the fetch of 2026-11-27. Anthropic's skill-creator, Lauren Tan's and Matt Pocock's repositories were read on 2026-12-04.
- Slimmed to what is specific to skills: the opening now says a skill is code and the architecture and code principles apply to it. Dropped "Keep each meaning in one place", which only repeats architecture and code's "one source of truth". Every other point stays.

## Sources
1. https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices (fetched 2026-11-27)
2. https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview (fetched 2026-11-27)
3. https://code.claude.com/docs/en/skills (fetched 2026-11-27)
4. https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills (fetched 2026-11-27)
5. https://agentskills.io/specification (fetched 2026-11-27)
6. https://github.com/anthropics/skills/blob/main/skills/skill-creator/SKILL.md (read 2026-12-04)
7. https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-for-agents/SKILL.md (read 2026-12-04)
8. https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-for-agents/SKILL-MECHANICS.md (read 2026-12-04)
9. https://github.com/mattpocock/skills/blob/main/CLAUDE.md (read 2026-12-04)
10. https://github.com/cursor/plugins/blob/main/pstack/skills/poteto-mode/playbooks/authoring-a-skill.md (read 2026-12-04)
11. https://github.com/cursor/plugins/blob/main/pstack/skills/poteto-mode/playbooks/eval.md (read 2026-12-04)
12. https://github.com/cursor/plugins/blob/main/pstack/docs/guide/09-make-it-yours.md (read 2026-12-04)
13. https://github.com/cursor/plugins/blob/main/pstack/skills/principle-encode-lessons-in-structure/SKILL.md (read 2026-12-04)
14. https://github.com/cursor/plugins/blob/main/pstack/skills/no-prose/SKILL.md (read 2026-12-04)
15. https://github.com/mattpocock/skills/blob/main/SCOPE.md (read 2026-12-04)
16. https://github.com/mattpocock/skills/blob/main/.agents/invocation.md (read 2026-12-04)
17. https://github.com/mattpocock/skills/blob/main/.agents/adr/0001-explicit-setup-pointer-only-for-hard-dependencies.md (read 2026-12-04)
18. https://github.com/mattpocock/skills/blob/main/.out-of-scope/new-skills.md (read 2026-12-04)
19. https://github.com/mattpocock/skills/blob/main/docs/productivity/writing-for-agents.md (read 2026-12-04)
20. https://github.com/mattpocock/skills/blob/main/skills/deprecated/README.md (read 2026-12-04)
