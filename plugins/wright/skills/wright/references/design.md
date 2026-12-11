# Design

Question the owner until every decision is settled. This step ends in decisions, not in a plan or in code.

1. **Read first.** Read the repo's own instructions, and the code and documents the task touches. Facts: see the section "Asking for the owner's word" in `SKILL.md`.
2. **Ask one question at a time.** Question him by that section.
3. **Let his answers open the next question.** Each answer settles a decision and frees the questions that hung on it. Go on until none is left.
   An architecture decision with no precedent in the codebase is not one of those questions, however sure the recommendation: do not put it to him as choices, and do not settle it yourself. It is what the three prototypes are for, and his pick among them settles it. Ask what the work must do (which devices, how long, what must not be lost) in the owner's own terms only: its choices name no mechanism (server, account, file, database), and his answer is recorded as a need, never as a decision about a mechanism. Say that how is left open for the prototypes.
4. **Close.** The step is done when every branch has been followed, every fact looked up, and nothing is assumed in silence. Give him the settled decisions as one numbered list, naming any architecture decision left for the prototypes, and ask whether everything is settled. On his yes: if the decisions call for a change, read `references/blueprint.md` and, without asking first, if the work has a screen or leaves an architecture decision open show him the competing versions (prototypes for an architecture decision, mock-ups for a screen), and otherwise the blueprint; if they call for no change, end, filing nothing.
