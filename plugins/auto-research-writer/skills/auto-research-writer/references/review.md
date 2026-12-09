# Review

The owner reviews each paper in its own pull request. He approves it by merging, refuses it by closing, and revises it by commenting or by editing the paper himself. There is no dialogue beyond that.

## His comments (mode `revise`)

The status JSON lists, under `unanswered`, his comments and reviews that no reply of yours has answered yet. Each comes with its key, its text, its pull request and branch, and, for a line comment, its file and line. Take the pull requests one at a time: check out the branch, and bring it up to date (`git pull --rebase`), since he may have edited the paper himself. His edits stand; never undo them. Then take his comments in order:

- **A question.** Answer it.
- **A change to the paper.** Weigh it first. If it would make a claim disagree with Scripture, or leave it with fewer than two witnesses, say so gently, with the grounds, and offer the better option. Otherwise make it. Revise the paper and its notes, run `check-paper` again, and commit: `Revise P007: <what changed>`.
- **Unclear.** If a comment can be read in ways that lead to different work, and no trial can settle it, ask, giving your recommendation and why. Make no change for that comment.

Then push. Answer each line comment in its own thread, so he reads the answer beside his words (`gh api repos/<owner/repo>/pulls/<n>/comments/<id>/replies -f body=...`). Then post one ordinary comment on that pull request that says, a line per item, what changed, and that ends with the hidden line naming every key it answers: `<!-- answered: ic-123, rc-456 -->`. That comment is how later runs know what is answered, so never leave it out.

His words govern. Gentleness is the default (presupposition rule 6): argue to sharpen the paper, not to win.

## His merge or his close

Nothing is needed. A merged paper is framework from then on. A closed paper is listed in the status JSON's `declined`, with what he said, so no later run repeats it without new grounds. Each paper he merges or closes frees a place, so the next run writes again.
