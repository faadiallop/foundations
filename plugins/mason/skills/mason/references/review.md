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

## The last read

When the last note is settled and a pick changed the text, read once more before the commit:

- Read the revised writing whole again, with what governs it. Find every place where a changed line no longer agrees with the text around it, with the earlier writing (such as earlier chapters), or with the repo's guide: a name, a fact or a detail now said twice, said two ways, or given at its second mention and missing from its first.
- Fix each one yourself, without asking, by the smallest change that sets it right, leaving every word his picks put in as he picked it. Reason: he asked for these to be fixed without his word.
- Where the only fix would change or remove a word he picked, ask him first: one question in the second pass's form, then apply his pick.
- Change only what his changes put out of step, and leave every other fault as it stands. Reason: by his rule, the points of a review are his, not yours.

## One commit

After the last read, commit every change, its fixes included, in one commit, with the message the repo's own rules give, or else `<the writing>: revise for the owner's review`. Where no pick changed the text, make no commit, and tell him plainly in one line that nothing in the text changed and nothing was committed.

- **The branch:** the writing's open branch, where it has one: commit there and push. Where it has none, cut a new branch from the branch the repo names for changes, or else its default branch; commit there, push, and open a pull request for it into that branch (`gh api repos/OWNER/REPO/pulls -f title=... -f head=... -f base=... -f body=...`). Never commit to the default branch.
- **The report:** the message that tells him of the commit gives each fix of the last read a line: where it is and what it changed.
- **The merge:** writing is meaning, so it merges only on his yes, by the merge rule in the `domain-principles` skill.
