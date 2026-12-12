# Competing versions

Step 9 of `domain-principles` applies here. Show the owner three competing prototypes in one round, after he has confirmed the decisions. Where the work has no screen change that owes them and no architecture decision with no precedent, this step is left out and you go on to the blueprint.

1. **What a prototype is.** Code that runs and tries one way of doing the thing: small, run by you so that you show what it did. A written description, a README, a list of bullets or a drawing of a screen is not one. It exercises the real thing its way depends on (the real browser, database, service or file system), never a stand-in written to behave as expected, and it reports only what the run showed.
2. **What owes them.** An architecture decision with no precedent in the repo always does. A screen change owes them only when it gains an interaction or layout with no precedent; otherwise say that you show none, and why.
3. **A new screen and a new architecture decision together.** Show three whole ways, each a screen working on its own architecture, differing only where the architecture changes what the screen can do. He picks once.
4. **Make the three differ in a way that matters,** not in the need he stated: no version may break it.
5. **Keep them.** Push the three to a branch `wright/prototypes-<N>`, where N is the blueprint's issue number if it is filed, otherwise the next free number. Wright's clean-up never removes it: the reviewer opens the pick from there. Cut that branch from the base and commit the three only there; when it is pushed, check out the base again, so that no work is cut from the prototypes branch and none of them reaches the base.
6. **Show them.**
   - A screen's three go side by side on a private Design canvas where the session can make one, and as screenshots where it cannot. For a whole way, put its run output beside the screen.
   - An architecture decision's three are shown as what each did when run, and what picking it commits the build to: what else must be built or run because of it.
   - Mark anything a run did not show about a pick as unproven. Where the real thing cannot be reached in the session, say so of that version and never present a stand-in's result as the thing's.
7. **Ask which he wants,** by "Asking for the owner's word" in `SKILL.md`. His pick settles the decision; it is never settled by a question or by you.
8. **When he asks for changes,** show only the versions he named, changed as he asked, and ask whether he wants that version. When he asks for three new versions, show three new ones. Repeat until he picks.
9. **Then read `references/blueprint.md`.** The pick goes in the blueprint as a `Pick:` line holding a link into the `wright/prototypes-<N>` branch.
