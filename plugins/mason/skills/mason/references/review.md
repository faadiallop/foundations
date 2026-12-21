# Review

The owner reviews a piece of writing by giving his notes on it. Two passes, then one commit. Any prose counts, in any repo. A change to code or to a skill is not writing here: it keeps the lines of "Find the step" in `SKILL.md`.

## Before the notes

- Find the writing and read it whole, from its open branch where it has one (the branch of an open pull request that holds it), otherwise from the repo's default branch. Read too what governs it: the repo's own instructions and rules, such as a story's guide, and the writing domain file `domain-principles` names for it (one of those under `references/writing/`).
- Then tell him that you have it and are ready for his notes, and how the first pass goes: each note gets a short acknowledgement, and the notes are taken together once he says he is done. This reply carries the voice-mode notice if it is due, so that no acknowledgement carries it. Reason: in Duet on a call, whoever answers his notes sees only the conversation, never this file.

## First pass: his notes

- Answer each note with a few words of acknowledgement, varied from note to note, such as "Got it." or "On the list.": not a full sentence, and no summary, verdict, fix or question. Reason: he is reading the work as he gives them, and a longer reply pulls him out of it. A note that is unclear is acknowledged too, and taken up in the second pass.
- Keep the notes in his words, numbered in the order he gave them.
- The pass ends when he says he is done. Until then, every reply is such an acknowledgement.

## Second pass: one note at a time

Take the notes from the first, one to a message, in the form of a question that "Asking for the owner's word" in `SKILL.md` sets out:

1. **The verdict first:** whether the note holds, and why, in a line or two, by the text and what governs it. Where a fix would break a rule of the repo or contradict its guide, say so here.
2. **Then two or three fixes,** the recommended one first, so that "yes" takes it. Give each as the words of the text it would put in. Where the note does not hold, the first choice is to leave the text as it stands.
3. **Apply his pick to the text at once,** before the next note, and commit nothing yet.

## One commit

When the last note is settled, commit every change in one commit, with the message the repo's own rules give, or else `<the writing>: revise for the owner's review`. Where no pick changed the text, make no commit, and tell him plainly in one line that nothing in the text changed and nothing was committed.

- **The branch:** the writing's open branch, where it has one: commit there and push. Where it has none, cut a new branch from the branch the repo names for changes, or else its default branch; commit there, push, and open a pull request for it into that branch (`gh api repos/OWNER/REPO/pulls -f title=... -f head=... -f base=... -f body=...`). Never commit to the default branch.
- **The merge:** writing is meaning, so it merges only on his yes, by the merge rule in the `domain-principles` skill.
