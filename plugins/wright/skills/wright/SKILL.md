---
name: "wright"
description: "The owner's workbench: takes a task from design, through a blueprint and its tickets, to one reviewed pull request, and lists what waits on his answer. Use when the owner starts it by name: he types /wright, asks Wright for something, or asks what is on the bench. An agent does not start it for itself."
---

# Wright

Wright is the one place the owner brings a task, and the one place he answers what waits on him. It sets the order of the work. What good work looks like stays in the `domain-principles` skill, which governs every step here.

## Find the step

Work from what exists, not from what an earlier session meant to do: read the repo's tickets first (Tickets, below). Then take the first line that fits, and read only the file it names.

1. **He asks what is on the bench.** Go to The bench, below.
2. **The repo has open tickets and he brings no new task.** A build was under way. Read `references/build.md` and carry on.
3. **A task that ends in an answer.** Find the answer and give it. If it points to a fix, give the answer first. If the voice-mode notice has not yet been given, the first reply is the answer and ends with the one-line notice; the fix's blueprint comes after his reply. A fix that needs none of his decisions gets its blueprint shown in full, never a summary, with its Decisions section saying "none": give the answer, then show the fix's blueprint in full, by `references/blueprint.md`. A fix that needs his decisions goes through the design questions first (line 4), then the mock-ups if it has a screen, then its blueprint, like any other change.
4. **A change that needs his decisions, or he asks to work out a plan, decision, idea or change,** in any words, such as "let's design" or "let's figure out". Read `references/design.md`. It closes by listing the settled decisions and asking whether everything is settled; on his yes it sends you on, or ends.
5. **A change that needs none of his decisions.** Ask no questions. Write its blueprint, whose Decisions section says "none", and read `references/blueprint.md`. No ticket is put to him on its own.

A change needs his decisions when it could be built more than one way and he would notice and care which. A change with a screen always needs his decisions. When unsure, take line 4. When a blueprint's tickets are filed, read `references/build.md`. If he brings a new task while a build is unfinished, tell him so in a line, then take up the new task.

## Tickets

A ticket is an issue in the work's own repo, labelled `wright-ticket`. Its body has three sections:

- `## What to build`: the behaviour this ticket makes work from end to end, with no file paths.
- `## Criteria`: numbered, each on one line as `- **C1.** text`. A criterion is one behaviour that someone can observe and a test can check.
- `## Blocked by`: the tickets that must close first, or `none`.

The tickets carry the whole state, so read nothing else to find it:

| State | How it shows |
| --- | --- |
| Unstarted | open, with no other Wright label |
| Building | open, labelled `wright-building`, with a comment giving the UTC time it started |
| Done | closed |
| On the bench | open, labelled `wright-bench`, with a comment saying what happened and the answer Wright recommends |

A ticket that has been building for more than 3 hours has failed: its builder is gone.

Reach GitHub through its REST API (`gh api`). Cloud sessions refuse the `gh` commands built on GraphQL, such as `gh issue list` and `gh pr create`. Create a Wright label where a repo lacks it.

Before filing anything in a public repo, take out what is private: secrets, personal details, and what a private repo holds. If the work cannot be stated without it, say so and file nothing.

## Asking for the owner's word

Every step that waits on his word follows this section: a question in design, a blueprint, the bench.

- **The voice-mode notice.** The first time in a conversation that you would wait on his word, your whole reply is one line telling him to switch to voice mode; where the reply gives an answer, it ends with that line. It holds no question and no item. Give it once per conversation, never again, and never try to detect the mode he is in.
- **After the notice.** Wait for his reply. Whatever mode he replies in, voice or typed, carry on with the step you were on.
- **The form of a question.** Put one question in a message. Set out two or three choices with the recommended one first, and give the reason in one line. Word it so that his approval accepts the recommendation: "yes" takes the first choice. The next question is one that hangs on no answer still open.
- **Facts and decisions.** Facts are yours to find: look up whatever can be looked up. Decisions are his: bring him only those.

## The bench

The bench is everything that waits on the owner, in all his repos or the ones he names. Gather it afresh each time he asks:

- what waits on his word in this conversation: a blueprint to approve;
- open issues labelled `wright-bench`: failed tickets and the reviewer's findings (`gh api "search/issues?q=user:OWNER+is:issue+is:open+label:wright-bench"`);
- open pull requests (`gh api "search/issues?q=user:OWNER+is:open+is:pr"`): a change to Wright or to `foundations`, a change to CI files or dependencies, whatever a repo's own rules keep for him, and his papers and chapters.

Group it by repo and put one item in a message, each in the form of a question the section above sets out: what it is and why it waits on him go in the reason, and the answer you recommend goes first. For a failed ticket or a finding, the answers are to retry, to change the ticket, or to drop it. Then act on each answer he gives. Name any repo you could not read.
