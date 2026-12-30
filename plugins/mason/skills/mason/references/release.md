# Release

A repo with a release workflow, `release.yml` in `.github/workflows/`, gathers its changes on `next`, and people meet them only when a release goes out. In any other repo a merge is the release, and nothing here applies.

This page says when a release is due, how he is asked, and what to do when one stops. How a release is prepared and started, what it tests, what it may use and who may start it stand in that repo's own instructions (its `CLAUDE.md`), which win, save where the merge rule in the `domain-principles` skill says that a release needs no yes from him.

## When one goes out

- **At once,** when a merged change that waits has a line `Release: now. <why>`. Whoever planned it wrote that line, for one of the two kinds in `references/blueprint.md`.
- **When small changes have piled up.** Each adds a day for every day since its merge, and at thirty days between them a release is due: ten changes after three days, or four after about a week.
- **When he says so,** whatever waits.

A release takes along everything that waits. The scheduled run reads what is due from the "Release:" lines of `next_work.py`.

## Start it, or ask him once

Where that merge rule or the repo's instructions let an agent start a due release without asking, make the list the repo asks for, start the release as the repo says, and tell him, in the run's note or the conversation, what went out. Put no question on the bench.

The rest of this section is for a repo that keeps his yes. For a release that is due:

1. **Make the list** that the repo's instructions ask for before a release.
2. **Put the question on the bench:** an open issue whose title begins "Before a release", labelled `mason-bench`. Where the repo's own step files such an issue, add the label to that one and file no other.
3. **Ask him,** in the run's note or in the conversation: what people would notice, in at most five plain lines, or one line that nothing he answers for has changed. Then "Shall I release it?"

**"Release it"** from him, with no such issue open: follow the three steps above, and ask him in that conversation.

**His yes,** in whatever conversation he gives it, starts the release there and then:

1. Look whether anything he answers for has merged since the list was made. If so, make the list again, show him in the same conversation only what is new, and start on his yes to that.
2. Start the release as the repo says, and watch its first job. A run can end green and release nothing: it has started once it has gone past that job with a release to prepare. Until then the issue stays open.
3. Then write his yes on the issue as a comment and close it, with `mason-bench` left on, since taking that label off starts a build.

A later run sees how it went. A release is out when the repo's newest issue labelled `release` names it.

**His "not yet"** is written on the issue as a comment, and the issue stays open on the bench. The note does not name it again until the day he gave has come, he brings it up, or a change that asks to go out at once has merged since. The list gives no "Release:" line meanwhile, so look for such a change among those merged into `next` since his comment.

## When one is stopped

The repo then has an open issue labelled `release-failed`, and no release starts there until it is closed. Whoever mends it, a run or a conversation, does this:

1. Comment `Mending since <UTC time>` on the issue first, so that nobody else takes it up too. Where somebody did so in the last three hours, leave it to them.
2. Mend what stopped it, by the repo's own instructions. Then run what failed, alone, by the cheapest check that fails without the mend: a free replay or test before a paid case, and a paid case before a paid suite.
3. Close the issue with a comment that names the mend and gives its `Cheapest proof:` line (`domain-principles`, step 8), and start the release again with that line where those instructions allow it.

Mend nothing, label the issue `mason-bench`, and comment what stopped the release and what you recommend, where:

- it is the third stop since the last release went out;
- another start would pass what the repo's instructions allow;
- the issue asks for his own hand: a database change, a setting or a secret;
- the mend would change an answer he approved, or doctrine.

**His answer** to a benched one, in whatever conversation he gives it, is written on the issue as a comment first. Never take `mason-bench` off a release issue, open or closed: that starts a build, and the release may still be stopped. No run takes it up from the bench, since the list gives no "Release:" line while the label is on. So whoever has his answer mends by it there and then, by the three steps above. A `Mending since` from before it went on the bench holds nobody off, and the issue is closed with the label left on. Where he says not yet, or the mend cannot be made, it stays open on the bench, with a comment saying why.

While a release is under way, or stopped and not on the bench, the scheduled run plans, finishes and starts nothing else in that repo, since whatever merged would go out with the next start.
