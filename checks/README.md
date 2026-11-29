# Checks on the design principles

These checks stand between a refresh of the design principles reference files and `main`, where every agent loads them. A refresh is ready for the owner only when every check passes, and it merges only when the owner approves it. A change that fails is to be withdrawn, not merged, and recorded in `logs/withdrawn.md`. Until the refresh tasks are updated to do that, a failing check simply leaves the pull request unmerged.

Each check below answers four questions: what it checks, how to run it, what it leaves as evidence, and what usually breaks. When a check changes, its entry here changes in the same pull request.

`.github/workflows/checks.yml` runs main's copy of these checks on every pull request, so a pull request cannot change the checks it is judged by. `validate.yml` runs the fixtures in `fixtures/`: a check counts only when it passes every good fixture and fails every bad one.

## Order

1. Scripture (planned, judged)
2. Witness (planned)
3. Source faithfulness (planned, judged)
4. Change integrity (planned)
5. Hygiene (planned)
6. Plainness and economy (planned)

Two mechanical gates run before any of these, so that no model reads a file that carries hidden or planted text: scope and scan. A third, seats, checks the shape of a file built on three seats, and a fourth, headings, checks that no section of a file vanishes unseen.

## Scope

- **Checks:** a pull request that changes any reference file, or `logs/withdrawn.md`, changes nothing else. A refresh can't touch the checks, workflows, skills, hooks or manifests.
- **Run:** `python3 -I checks/run.py scope --repo DIR --base SHA --head SHA`
- **Evidence:** each out-of-scope path, by name.
- **Breaks:** a pull request that adds a new domain file and its row in `SKILL.md` together fails. Add the row in a separate pull request after the file.

## Scan

- **Checks:** every reference file and the log, for hidden characters (zero-width, bidirectional, Unicode tag characters, controls), HTML tags and comments, code blocks, links or long encoded runs outside the Sources section, text addressed to an agent, and commands outside inline code. The log may hold only its fixed opening and rows of a fixed shape, so nothing copied from a fetched page reaches the next run.
- **Run:** `python3 -I checks/run.py scan --root DIR`
- **Evidence:** file, line and reason for each finding.
- **Breaks:** the phrase list catches crude planted text only. The witness check (two independent sources) and the judged checks guard against subtler poisoning.

## Seats

- **Checks:** a reference file with a `Seats:` line names exactly three different seats there, and every point in it ends with a parenthesis naming who holds it: two or more of the declared seats, `one witness: <seat>`, or `platform: <owner>` for a fact its owner settles. Each line under `## Rulings` gives its ground (`Ground:`). A file with no `Seats:` line is not yet rebuilt and is not checked.
- **Run:** `python3 -I checks/run.py seats --root DIR`
- **Evidence:** file, line and reason for each point that fails.
- **Breaks:** it checks that seats are named, not that they hold the point: the judged source-faithfulness check (planned) does that. A point whose tag is a mere label passes.

## Headings

- **Checks:** when a `## ` heading of a changed reference file is gone after the change, the file's "Changed since last refresh" section names it, or the check fails. A file deleted whole fails too. A heading that is new, or kept, needs nothing.
- **Run:** `python3 -I checks/run.py headings --repo DIR --base SHA --head SHA`
- **Evidence:** file and the heading that went without a word. Its fixtures are in `fixtures/headings.json`.
- **Breaks:** it asks for the heading's name in that section, not for a reason: a bare mention passes, so the owner reads the reason. A heading renamed counts as gone until the old name is mentioned.
