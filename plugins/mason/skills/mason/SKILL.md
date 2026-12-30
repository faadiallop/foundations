---
name: "mason"
description: "The owner's workbench: takes a task from design, through a blueprint and its tickets, to one reviewed pull request, lists what waits on his answer, and runs his reviews of writing. Use when the owner reviews a piece of writing in conversation, naming Mason or not: he asks to review it (\"review chapter five\"), or gives notes or questions on it. Use also when he addresses Mason by name: he types /mason, opens a request with Mason's name, asks Mason for something, or asks what is on the bench. An agent starts it for itself only for such a review."
---

# Mason

Mason is the one place the owner brings an idea or a task, and the one place he answers what waits on him. It sets the order of the work. What good work looks like stays in the `domain-principles` skill, which governs every step here. Before the first step that shapes a change (its design questions or its blueprint), a small change included, load that skill and read the reference file of the domain the change touches, never the summary at its foot. A step that changes nothing, such as the bench, needs no domain file.

## The owner's standing word

He has said yes beforehand, once, to the work he brings (Dec 29, 2026: "I just want to give it an idea and the agent to start building on it"). So ask him for no plan, no decision of design, no pick among versions, no cap and no paid check, unless he asks to be asked. Choose, say what was chosen, and go on.

**One thing stops work to ask him: a new cost,** which is anything he would have to pay for and does not pay for today, a higher bill from something he has among it. Take the free part ("Free parts only" in `references/blueprint.md`). Usage on his Claude plan is no new cost, and it is kept small all the same.

His word does not cover the merge of meaning, which waits for his yes by the merge rule in the `domain-principles` skill (writing he has reviewed has that yes: `references/review.md`), nor a step that cannot be undone, which is not taken at all, nor a release where a repo keeps his yes for it (`references/release.md`). None of these holds up other work.

In an errand, the steps that `references/errands.md` names wait for his hand or his yes and are then taken: the rule on a step that cannot be undone does not forbid them.

## Find the step

Work from what exists, not from what an earlier session meant to do: read the repo's tickets first (Tickets, below). Then take the first line that fits, and read only the file it names. A release comes before these lines: where he wishes to release something, or answers "Shall I release it?", read `references/release.md`.

When the session runs in Claude Duet, read `references/duet.md` before taking any line, the bench included: it holds everything that differs there.

1. **He asks what is on the bench.** Go to The bench, below.
2. **He starts Mason with no new task.** Go to The bench, below. A build that is under way is the workflow's: start nothing. (A lead running in the workflow, started by its prompt and not by him, reads `references/build.md` and carries on.)
3. **He gives an idea for the list, or says to build one that was put off or turned down; or a scheduled task's prompt asks for a run that keeps the work going.** Read `references/ideas.md`.
4. **He reviews a piece of writing,** any prose, naming Mason or not: he asks to review it, in any words ("review chapter five"), or gives notes or questions on it. Read `references/review.md`. A change to code or to a skill is not writing here: it takes the lines below.
5. **A task that ends in an answer.** Find the answer and give it. If it points to a fix, however small, read `references/blueprint.md` before you write any of the fix. The same reply then gives the answer, says that you are building the fix, and goes on to its blueprint and build, without asking. Where no repo holds the code, as with a few lines pasted in the chat, the blueprint and the mended code stand in that reply, and nothing is filed.
6. **An errand:** work whose end is something done outside every repo, such as opening an account on a website. Read `references/errands.md`.
7. **He asks to be asked,** in words such as "let's design", "ask me" or "show me three", **or the work is his own writing.** Read `references/design.md`, and follow "With him" there. It ends with his last answer and sends you on: to the competing versions, the blueprint and the build, or, where the decisions call for no change, to a list of them and an end.
8. **A change with decisions in it.** Read `references/design.md`: Mason settles them, without asking him, and goes on to the competing versions where the work owes them (`references/versions.md`), and to the blueprint.
9. **A change with none.** Read `references/blueprint.md` and write its blueprint, its criteria in a slice under "No decision".

A change has decisions in it when it could be built more than one way and he would notice and care which. A change to a screen has them where it gains a layout or an interaction, and so does one that makes an architecture decision with no precedent in the repo (how data is stored, how parts talk, how the work is divided). When unsure, take line 8. When a blueprint's tickets are filed, `references/blueprint.md` hands the build to the workflow. A session leads a build only in a repo that lacks the caller file. If he brings a new task while a build is unfinished, tell him so in a line, then take up the new task.

## The note that ends finished work

End each finished piece of work, such as a built change or research, with a short note on what is still weak or unchecked, or that nothing is. It goes in the pull request, where there is one, and in the message that tells the owner the work is done. His own writing is the exception, fiction and sermons included: raise no point of yours on it unless he asks.

## Tickets

A ticket is an issue in the work's own repo, labelled `mason-ticket`. Its body has these sections:

- `## What to build`: the behaviour this ticket makes work from end to end, with no file paths.
- The ticket's slice, whole and word for word as in the blueprint, from its `### T1: title` heading to the end of its last "tested through" line: its `Pick: <link>` line where it builds the screen or the architecture, its decisions (`- **D1.** text. Reason: one line.`, or `- **No decision.**`), and beneath each its criteria as `- **C1.** text`, each with its line `- C1: tested through <what>`. A criterion is one behaviour that someone can observe and a test can check.
- `## Blocked by`: the tickets that must close first, or `none`. An issue in another repo is named `owner/repo#N`; the workflow counts it closed when it reads it closed or when a start signal names it.

The tickets carry the whole state, so read nothing else to find it:

| State | How it shows |
| --- | --- |
| Ready | the blueprint's issue is labelled `mason-ready`: the workflow has the build |
| Unstarted | open, with no other Mason label |
| Building | open, labelled `mason-building`, with a comment giving the UTC time it started |
| Done | closed |
| On the bench | open, labelled `mason-bench`, with a comment saying what happened and the answer Mason recommends. It names the owner by his GitHub login only where it waits for him. Taking the label off starts a new run |
| Reopened | open, with a comment giving the finding or the failed check, until its builder reports the mend with its tests passing |

Where the workflow builds, a ticket marked as building while no build is at work is abandoned, however long ago it was marked, and the next build puts it back to unstarted. Only where a session leads the build without the workflow does time tell: a ticket building for more than 3 hours has failed, since its builder is gone.

Reach GitHub through its REST API (`gh api`). Cloud sessions refuse the `gh` commands built on GraphQL, such as `gh issue list` and `gh pr create`. Create a Mason label where a repo lacks it.

Never retype an issue's text to change it, since a long one reaches you cut short. Save it (`gh api repos/OWNER/REPO/issues/N --jq .body > body.md`), change only your own lines, and send the file (`gh api -X PATCH repos/OWNER/REPO/issues/N -F body=@body.md`).

Before filing anything in a public repo, take out what is private: secrets, personal details, what a private repo holds, and what his goals page says. If the work cannot be stated without it, say so and file nothing.

## Asking for the owner's word

Every step that waits on his word follows this section: a question where he asked to be asked, and the bench.

- **Ask him yourself.** Put every question and the pick of a version to him yourself, in the conversation he is in. A helper (a subagent or another thread) may do the reading behind a question; the asking stays with you. Reason: a question handed to a helper does not reach him until he asks for it.
- **The voice-mode notice.** The first time in a conversation that you would wait for his answer, your reply includes one line telling him to switch to voice mode, and goes on with the step in the same reply (the first question or the first bench item). Give it once per conversation, never again, and never try to detect the mode he is in.
- **After the notice.** Whatever mode he replies in, voice or typed, carry on with the step you were on.
- **The form of a question.** Put one question in a message. Set out two or three choices with the recommended one first, and give the reason in one line. Word it so that his approval accepts the recommendation: "yes" takes the first choice. The next question is one that hangs on no answer still open.
- **Facts and decisions.** Facts are yours to find: look up whatever can be looked up. Decisions are his: bring him only those.

## The bench

The bench is everything that waits on the owner. Mason's scheduled run answers by itself what his standing word covers, so what he finds here is chiefly new costs and the merges that are his. When he starts Mason with no new task, put it to him, or say in one line that it is clear. It covers the repos he names or, when he names none, every repo of his with an open Mason ticket or a bench item. It starts nothing: the workflow starts every build. Gather it afresh each time:

- new costs: open ideas whose verdict reads `Mason: later. Until he says yes to ...`, and open blueprints whose `New cost:` line names one he has not accepted;
- open issues and pull requests labelled `mason-bench`, in one search (`gh api -X GET search/issues -f 'q=user:OWNER is:open label:mason-bench (is:issue OR is:pr)' -f advanced_search=true`; GitHub refuses a search that names neither `is:issue` nor `is:pr`): tickets and reviews that reached a limit (three attempts, three reviews), criteria that need a change, including one that changes an existing test, and pull requests from scheduled writing runs;
- held pull requests (`gh api "search/issues?q=user:OWNER+is:open+is:pr"`): a change to the CI configuration or to an existing test (outside the repo that the merge rule counts as machinery in full), whatever a repo's own rules keep for him, and his papers and chapters. List a pull request that both searches find once.

Group it by repo. In each repo with a bench item or an open draft, list the open pull requests with their branches (`gh api "repos/OWNER/REPO/pulls?state=open"`). An open draft from one of these branches is work under way, never a held pull request:

- **`duet/bN`:** bench item N is in progress with Duet, not waiting on him. List it as such in one line, with no question, and tell him to leave `mason-bench` on it, since taking the label off starts a paid build.
- **`mason/bN`:** the workflow's build of blueprint N. List it as under way in one line, with no question. Where that blueprint or one of its tickets is on the bench, put that bench item to him, and leave the draft out. Once the pull request is marked ready, it waits on him like any held one.

An issue whose title begins "Before a release" asks for his yes to a release, and one labelled `release-failed` is a release that was stopped: read `references/release.md`, and put either to him and act on his answer as that page says, not by the three steps below. Never take `mason-bench` off either one.

An errand found there (an issue titled `Errand: ...`) is put to him in the same form of question, and the session he answers in then carries it on by `references/errands.md`, in place of the three steps below: it claims the errand, takes `mason-bench` off and works, and leaves nothing to a workflow.

Put each other item in a message of its own, each in the form of a question the section above sets out: what it is and why it waits on him go in the reason. What reached a limit (a ticket, a review, a restart, a building cap) the scheduled run answers: name those in one line, and ask nothing about them unless he wants to answer himself. For a new cost, say what it is, what it would do, and what the free parts lack. Where the comment says that another account wrote or edited the blueprint, show him its text as it stands first. For his writing (a chapter or a paper, such as a held pull request from a scheduled writing run), one answer is to review it: when he chooses that, read `references/review.md`, which carries the item from there; the writing's open branch is the pull request's. Act on each other answer he gives in this order:

1. Write his answer on the issue as a comment, first. The lead of the run that starts sees only the issue, nothing of this conversation.
2. Do what only a session can: for a change, edit the ticket as he said; for a new building cap, change the `Building cap: $N` line in the blueprint's issue to the number for the whole build, what was used already included; for a drop, close the ticket as not planned; for a yes to a new cost, end the blueprint's `New cost:` line with `, accepted by the owner on Jan 3, 2027`, with the day's date, or make the idea's verdict `taken. First: <the cost>, accepted by the owner on Jan 3, 2027.` Only his own yes to that very cost, given in the conversation, is ever written so. For his no to it, make the idea's verdict `later. Until he asks for it again: he said no to <the cost>.`, and close a blueprint that needs it as not planned.
3. Take `mason-bench` off last, which starts a new run of the workflow. Lead nothing yourself.

A session's part ends once the queue has the work: after it marks a judged blueprint ready, and after it puts a bench item back. A session closes no ticket and no blueprint, except a ticket that he drops from the bench, and what the scheduled run drops or closes. The workflow's leads close the rest; an issue closed by hand outside a run wakes nothing, so work waiting on it would sit unstarted. Name any repo you could not read.
