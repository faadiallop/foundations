# Mason

Mason is the owner's workbench: the one place he brings an idea or a task, and the one place he answers what waits on him. It is one skill, and only the owner starts it, or the scheduled task he set up. Type `/mason` (in full, `/mason:mason`) with the idea or the task, or ask "what's on the bench?". To review a piece of writing, just ask ("review chapter five") or give your notes on it: that starts it without its name.

To turn it on, enable `mason` among the account's plugins (Customize > Plugins), or in Claude Code run:

```
/plugin install mason --marketplace faadiallop/foundations
```

## The line of work

The owner's standing word covers all of it (`skills/mason/SKILL.md`): he approves no plan, no decision of design, no pick and no cap. One thing stops the work to ask him, a new cost.

An idea he gives for the list is filed as an issue labelled `mason-idea`, then sorted: taken, put off until something comes first, or turned down with its reason. The taken ones are ranked by a script, by the order of his goals, and planned in turn by a scheduled task (`skills/mason/references/ideas.md`), which also looks once a week for new open-source projects that would serve the work. A task that ends in an answer gets its answer. A change goes down this line:

1. **Design.** A fresh planner, on a stronger model than the builders and at high effort, lists the decisions and settles each from what the owner has said, the principles of the domain, and free over paid. It asks him, one question at a time, only where he asked to be asked or the writing is his own.
2. **Prototypes.** Only after the other decisions are settled, Mason builds three competing prototypes in one round, by step 9 of the domain principles: for an architecture decision with no precedent, and for a screen change that gains an interaction or layout with no precedent. The three are kept on a branch `mason/prototypes-<N>`, and a fresh agent that built none of them runs them and picks one, by a measure written down beforehand. Where there is neither, this step is left out.
3. **Blueprint.** What and why, with what is new to pay for and each outside part it uses, its licence and the free ones looked at; then the slices: each slice holds its decisions, with their criteria beneath and a "tested through" line under each, and a change with no decision in it puts its criteria under "No decision". A fresh judge then tries to turn the blueprint down, and Mason mends it. Each blueprint carries two caps, one on what its building may use and one on its paid checks.
4. **Tickets.** Mason files the blueprint and cuts its tickets as issues in the work's own repo. Each ticket carries its slice whole. A script checks that every slice is in its ticket in the words that were judged, with every criterion's "tested through" line, that a picked prototype's `Pick:` line is a link into a `mason/prototypes-<N>` branch and reaches a ticket, and that nothing in it is newly paid for without the owner's yes.
5. **Hand-off.** Mason marks the blueprint's issue `mason-ready`, checks that a run began or waits its turn, tells the owner the workflow has the build, and stops. A repo without the caller file `.github/workflows/mason.yml` is the one exception: Mason says so, builds a small blueprint in the session, whose pull request adds the caller and names the secrets to save, and for a larger one opens a pull request with the caller alone first. In Claude Duet, machinery goes to the workflow too: Duet opens the build's draft pull request, follows it, and gives him one note when the build is over; a blueprint that holds meaning is filed with `mason-bench` on and built in a background task, with no paid run. `skills/mason/references/duet.md` holds all that differs there.
6. **Build.** In the workflow, a lead agent leads. One builder builds each ticket, test first, and mends its own work, with three attempts at a failing test. The lead accepts the work on the builder's report, runs no test itself, and merges it into the blueprint's branch.
7. **Review.** A fresh reviewer, who built none of it, checks the whole branch against every criterion. A finding that must be mended is a comment on its ticket, which goes back to its builder; the review then runs again. After three reviews that still raise one, the work goes on the bench, where Mason's scheduled run answers it.
8. **Pull request.** One for each blueprint, a draft from before the first builder. It is marked ready only when the last review raised nothing that must be mended and every CI check has passed. Mason then merges it. Its body says what was set aside, and what is still weak or unchecked. What the merge rule in the `domain-principles` skill keeps for him (a change to CI configuration among it) waits for his yes. When the build is over, however it ended, the workflow sends him one message on the pull request.

**Errands.** Work whose end is done outside every repo, such as opening an account on a website, takes no blueprint or pull request. Mason does all that is its own, then brings him his steps in one sitting. Two kinds of step are his: those for his hand (signing in, passwords, codes, proofs that he is a person, card and ID data, paying, and opening an account with its terms) and those that wait for his yes (sending, posting, agreeing, giving a new personal detail, letting someone into an account, changing who can see something, and deleting). The errand is closed once its result has been seen on the real site. The scheduled run carries one on too, but only looks and prepares: it takes no step that anyone else would see, and uses no saved login. One optional setting: set the connector tools that send, post or delete to "Always ask", which asks him before each use in every mode.

Mason gives a voice mode notice; see the asking section of `skills/mason/SKILL.md`. The bench, everything that waits on him, chiefly new costs and the merges that are his, is put to him one item at a time, grouped by repo, whenever he starts Mason with no new task (or a line says it is clear). Answering an item writes his answer on the issue, edits or closes the ticket if he said so (a drop closes it as not planned), then takes `mason-bench` off last, which starts a new run.

A change with no decision in it skips the design step and gets a blueprint whose criteria sit in a slice under "No decision". Every change has a blueprint.

The tickets carry the state. If a session ends midway, type `/mason` in a new one: it reads the tickets and carries on from what was pushed.

## Where things are

| File | Holds |
| --- | --- |
| `skills/mason/SKILL.md` | the router: how to find the step, the form and states of a ticket, the shared rules for asking the owner's word, and the bench |
| `skills/mason/references/ideas.md` | filing and sorting an idea, the scheduled run that keeps the work going, the answers it gives when work stops, and the weekly look for new projects |
| `skills/mason/references/errands.md` | errands: work done outside every repo, whose step is whose, the issue that holds it, and how the result is seen |
| `skills/mason/references/design.md` | the design step, with the planner's model named at its top |
| `skills/mason/references/versions.md` | the three competing prototypes and the pick |
| `skills/mason/references/blueprint.md` | the blueprint, the search for free parts, the judging with the judge's model, and the cutting of tickets |
| `skills/mason/references/build.md` | the build, the review and the pull request, with the three models named at its top (lead, builder, reviewer) |
| `skills/mason/references/duet.md` | everything that differs in Claude Duet: machinery goes to the workflow, and a blueprint that holds meaning is filed with `mason-bench` on and built in a background task, with no paid workflow run |
| `skills/mason/scripts/check_tickets.py` | the check that every criterion is in a ticket, and that nothing is newly paid for without the owner's yes |
| `skills/mason/scripts/next_work.py` | the list of what the scheduled run has to do, with his ideas in their order |
| `skills/mason/scripts/sort_idea.py` | writes the verdict on an idea, or the claim of the session that plans it, and leaves his words as they are |
| `skills/mason/scripts/new_projects.py` | searches GitHub and Hugging Face for the open-source projects that lately appeared, for the needs in `open-source-watch.md` or for a plan's own words |
| `skills/mason/scripts/file_field.py` | the filing step: files a blueprint and one ticket, marked `mason-ready`, that build the seated file for a field with none |

Each script's tests lie beside it. `python3 -I checks/verify.py` runs them from the repo root.

## What this first version leaves out

- **Builders side by side.** They run one after another.
- **An identity for the builders.** They push as the owner's own account, so no branch rule can yet tell a builder from him. A GitHub App of their own is the remedy, and comes after the first run.
- **A bench that sees other conversations.** A question put to the owner waits in the conversation that asked it. The bench reads GitHub: issues and pull requests labelled `mason-bench`, and open pull requests.
- **A lock on who starts it.** Its description tells agents to leave it to the owner, and nothing enforces that. The field that would enforce it is one the repo's checks do not read yet.
- **A glossary,** decision records, playbooks and retros, until a run shows the need.

## Why the criteria come first, and why another reviews

The measure is set before the building, and the building is tried by it (Exod. 25:40 with 39:42–43). The builder is not his own measure (Prov. 27:2; 2 Cor. 10:12). The repo's own instructions give this ground for every check here; Mason applies it to a single change.

## Where its parts come from

Mason follows two sets of skills, both under the MIT licence. No file of theirs is copied whole. These parts were adapted from them, as they stood on 2026-12-10:

| Part of Mason | Adapted from |
| --- | --- |
| Design: each question with a recommended answer; facts looked up, decisions asked | Matt Pocock, [grilling](https://github.com/mattpocock/skills/blob/de544d8daf3a6da0c6e55fee8b0c136bef0b1b8e/skills/productivity/grilling/SKILL.md) |
| Blueprint: each criterion tested at the highest boundary that serves; no file paths | Matt Pocock, [to-spec](https://github.com/mattpocock/skills/blob/de544d8daf3a6da0c6e55fee8b0c136bef0b1b8e/skills/engineering/to-spec/SKILL.md) |
| Slices and tickets: thin cuts through every layer, each sized for one fresh context and naming what blocks it | Matt Pocock, [to-tickets](https://github.com/mattpocock/skills/blob/de544d8daf3a6da0c6e55fee8b0c136bef0b1b8e/skills/engineering/to-tickets/SKILL.md) |
| Builder: one test at a time, failing before it passes | Matt Pocock, [tdd](https://github.com/mattpocock/skills/blob/de544d8daf3a6da0c6e55fee8b0c136bef0b1b8e/skills/engineering/tdd/SKILL.md) |
| Builder: a test that fails for the intended reason; a report of the output before and after | Lauren Tan, [tdd](https://github.com/cursor/plugins/blob/d618077ddf2fa8e8f35e0616b18c8692677a4efb/pstack/skills/tdd/SKILL.md) |
| Competing versions: three that differ in a way that matters, compared before committing | Lauren Tan, [principle-exhaust-the-design-space](https://github.com/cursor/plugins/blob/d618077ddf2fa8e8f35e0616b18c8692677a4efb/pstack/skills/principle-exhaust-the-design-space/SKILL.md) |
| Reviewer: what is missing, what was not asked for, and what is met in name only | Matt Pocock, [code-review](https://github.com/mattpocock/skills/blob/de544d8daf3a6da0c6e55fee8b0c136bef0b1b8e/skills/engineering/code-review/SKILL.md) |
| Reviewer: the two questions put to each test; expected values taken from the requirement | Lauren Tan, [principle-test-behavior-not-implementation](https://github.com/cursor/plugins/blob/d618077ddf2fa8e8f35e0616b18c8692677a4efb/pstack/skills/principle-test-behavior-not-implementation/SKILL.md) |
| State read from what exists; a builder's stale claim told by its age | Lauren Tan, [principle-make-operations-idempotent](https://github.com/cursor/plugins/blob/d618077ddf2fa8e8f35e0616b18c8692677a4efb/pstack/skills/principle-make-operations-idempotent/SKILL.md) |
| Proof on the real thing, never on a report | Lauren Tan, [principle-prove-it-works](https://github.com/cursor/plugins/blob/d618077ddf2fa8e8f35e0616b18c8692677a4efb/pstack/skills/principle-prove-it-works/SKILL.md) |

Their notices follow, as the licence asks.

### Matt Pocock's skills

```
MIT License

Copyright (c) 2026 Matt Pocock

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### Lauren Tan's pstack

```
MIT License

Copyright (c) 2026 Lauren Tan

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
