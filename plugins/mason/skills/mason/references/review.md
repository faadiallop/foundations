# Review

The owner reviews a piece of writing by giving his notes on it. Two passes, a last read, one commit, then the merge. Any prose counts, in any repo. A change to code or to a skill is not writing here: it keeps the lines of "Find the step" in `SKILL.md`.

## Before the notes

When he asks for a review, be ready for his notes at once:

- **Answer first, before you open the writing or run anything for the review:** tell him you are ready for his notes, and how the first pass goes: each note gets a short acknowledgement, and the notes are taken together once he says he is done. This reply carries the voice-mode notice if it is due, so that no acknowledgement carries it. Reason: he wants to give notes the moment he asks, and in Duet on a call, whoever answers them sees only the conversation, never this file.
- **Then read, while the notes come in.** Find the writing and read it whole, from its open branch where it has one (the branch of an open pull request that holds it), otherwise from the repo's default branch. Read too what governs it: the repo's own instructions and rules, such as a story's guide, and the writing domain file `domain-principles` names for it (one of those under `references/writing/`). Finish before the second pass.
- **Anything else the work's instructions run on a review,** such as an automated review, runs alongside too, in helpers that are never shown his notes.

## First pass: his notes

- Answer each note with a few words of acknowledgement, varied from note to note, such as "Got it." or "On the list.": not a full sentence, and no summary, verdict, fix or question. Reason: he is reading the work as he gives them, and a longer reply pulls him out of it. A note that is unclear is acknowledged too, and taken up in the second pass.
- Keep the notes in his words, numbered in the order he gave them.
- The pass ends when he says he is done. Until then, every reply is such an acknowledgement.

## Second pass: one note at a time

Take the notes from the first, one to a message, in the form of a question that "Asking for the owner's word" in `SKILL.md` sets out:

1. **The text first:** quote the current words with enough around them to read them in place, the words at fault in bold.
2. **Then the recommendation:** whether the note holds, and why, in a line or two, by the text and what governs it, and two or three fixes, the recommended one first, so that "yes" takes it. Give each fix as the words of the text it would put in. Where a fix would break a rule of the repo or contradict its guide, say so. Where the note does not hold, the first choice is to leave the text as it stands.
3. **Apply his pick to the text at once,** before the next note, and commit nothing yet.

## The last read

When the last note is settled, read once more before the commit, whether or not a pick changed the text. Read the revised writing whole, with what governs it, and look for every slip and every place where it contradicts itself, the earlier writing (such as earlier chapters) or the repo's guide. Sort each one:

- **Small: fix it yourself, without asking.** A name, a fact or a detail said two ways or twice, a detail given at its second mention and missing from its first, a slip of spelling or grammar, whether his picks caused it or it was there before. Make the smallest change that sets it right, leaving every word his picks put in as he picked it. Reason: he wants only what is critical brought to him.
- **Critical: ask him before the merge.** A contradiction or fault that no small, plain fix settles: setting it right would take a substantial change to the chapter or the story, a change to another chapter, or a choice about what happens, what a person knows or wants, or how the world works (in other writing, about what it claims). So is one whose only fix would change a word he picked. Ask in the second pass's form, one question to a message, and apply his pick.
- **Neither: leave it.** A line that could be better is no fault. Reason: by his rule, the points of a review are his, not yours.

## One commit, then the merge

After the last read, commit every change, its fixes included, in one commit, with the message the repo's own rules give, or else `<the writing>: revise for the owner's review`. Where nothing changed the text, make no commit, and tell him so.

- **The branch:** the writing's open branch, where it has one: commit there and push. Where it has none, cut a new branch from the branch the repo names for changes, or else its default branch; commit there, push, and open a pull request for it into that branch (`gh api repos/OWNER/REPO/pulls -f title=... -f head=... -f base=... -f body=...`). Never commit to the default branch.
- **The merge:** then merge the writing's pull request without asking, once its checks pass. He has said yes to this beforehand, for every review (Dec 29, 2026): the merge rule in the `domain-principles` skill counts it as his yes. Mark a draft ready first (`gh api -X POST repos/OWNER/REPO/pulls/NUMBER/ccr/ready_for_review`), then merge (`gh api -X PUT repos/OWNER/REPO/pulls/NUMBER/merge`). Where the base branch has moved and the two conflict, bring it into the writing's branch and keep both sides' changes; where both cannot stand, that is critical.
- **Leave it open** and say why where he has not finished his notes or tells you to wait, where a check fails that no small fix to the writing mends, or where the pull request also changes code, checks, a rule or an agent's instructions: his yes covers the writing and what goes with it, such as a story's guide.
- **The report:** the message that ends the review says in one line whether it merged, and gives each fix of the last read a line: where it is and what it changed.
