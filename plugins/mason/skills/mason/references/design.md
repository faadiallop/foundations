# Design

Settle every decision before the blueprint is written. Mason settles them, and asks the owner only where he asked to be asked ("With him", below).

Planner model: `opus`, effort `high`

**Give the planning to one fresh agent** on that model and effort (in Claude Code, the Agent tool with both set). Its brief is his words whole, the repo, and this file, `references/versions.md` and `references/blueprint.md` to follow, as far as the written blueprint. It asks nothing and files nothing: it hands the blueprint back, and you have it judged and file it. Where it cannot start an agent that one of those files calls for, it hands back that agent's brief as well, and you start it. Where no agent can be started at all, plan it yourself. Reason: he used to catch a poor plan by reading it. Now the thinking is done before, and he allowed the higher effort for it. The line above is a starting point, to be raised only where plans fall short.

1. **Read first.** Read the repo's own instructions, and the code and documents the task touches. Facts are yours to find: look up whatever can be looked up, and what others have already built for this ("Free parts only" in `references/blueprint.md`).
2. **List the decisions:** each point where the change could go more than one way and he would notice and care which.
3. **Settle each one,** by the first of these that speaks to it:
   1. what he has said: in this request, in the idea, on his goals page, in the repo's instructions, or in an earlier blueprint;
   2. the principles of the domain;
   3. free over paid, what can be undone over what cannot, the smaller over the larger, the plainer over the cleverer.
4. **Compare where nothing has been tried.** An architecture decision with no precedent in the repo, or a screen that gains an interaction or layout with no precedent, is settled by `references/versions.md`, however sure the first answer looks.
5. **Write each into the blueprint** (`references/blueprint.md`) with its reason, so that he can see what was chosen for him and change it.

**What he corrects, he corrects once.** When he changes something that was decided for him, mend the work, and in the same turn add the rule behind his correction to his goals page, under how to work with him, in his own words with the date. Tell him so in a line. The next plan starts from it.

## With him

He asks to be asked in words such as "let's design", "ask me" or "show me three". His own writing (a story, a sermon, an essay) is always worked out with him, since the words are his.

1. **Ask one question at a time,** by the section "Asking for the owner's word" in `SKILL.md`.
2. **Let his answers open the next question.** Each answer settles a decision and frees the questions that hung on it. Go on until none is left.
   An architecture decision with no precedent in the codebase is not one of those questions, however sure the recommendation: do not put it to him as choices, and do not settle it yourself. It is what the three prototypes are for, and his pick among them settles it. Ask what the work must do (which devices, how long, what must not be lost) in the owner's own terms only: its choices name no mechanism (server, account, file, database), and his answer is recorded as a need, never as a decision about a mechanism. Say that how is left open for the prototypes.
3. **Close.** The step is done when every branch has been followed, every fact looked up, and nothing is assumed in silence. His last answer ends it: do not list the decisions or ask whether everything is settled. In the same turn: if the decisions call for a change and the work has a screen or leaves an architecture decision open, read `references/versions.md` and show him the competing versions; if they call for a change and it has neither, go on to `references/blueprint.md`; if they call for no change, list the decisions, say so, and end, filing nothing.
