# Checks on the domain principles

These checks stand between a refresh of the domain principles reference files and `main`, where every agent loads them. A refresh is ready for the owner only when every check passes, and it merges only when the owner approves it. A refresh that fails is to be withdrawn, not merged, and recorded in `logs/withdrawn.md`. Until the refresh tasks are updated to do that, a failing check simply leaves the pull request unmerged.

Each check below answers four questions: what it checks, how to run it, what it leaves as evidence, and what usually breaks. When a check changes, its entry here changes in the same pull request.

`.github/workflows/checks.yml` runs main's copy of these checks on every pull request, so a pull request cannot change the checks it is judged by. `validate.yml` runs the pull request's own copy, fixtures first: a check counts only when it passes every good fixture and fails every bad one.

Before opening a pull request, run `python3 -I checks/verify.py` from the repo root (`python` where the machine has no `python3`, as on Windows). It is the command `validate.yml` runs: the fixtures of both scripts, then every check here that needs no base commit, the tests of the ticket-checking script and of Wright's build scripts among them. The three that compare with a base (scope, headings and kept) take `--repo . --base origin/main --head HEAD`.

## Order

Two mechanical gates run before any of these, so that no model reads a file that carries hidden or planted text: scope and scan. A third, seats, checks the shape of a file built on three seats, and a fourth, headings, checks that no section of a file vanishes unseen.

Those four are in `run.py` and guard the reference files. Four more are in `verify.py` and guard the repository as a whole: content, machinery, scripts and kept.

## Scope

- **Checks:** a pull request that changes any reference file, or `logs/withdrawn.md`, changes nothing else. A refresh can't touch the checks, workflows, skills, hooks or manifests. A reference file moved with its content unchanged (git's exact rename) doesn't count: a move brings nothing new into a file, so it doesn't make a pull request a refresh. The headings check skips such a move too. While files move between folders, `ROOTS` in `checks/run.py` lists both, so main's copy of the checks can judge the move.
- **Run:** `python3 -I checks/run.py scope --repo DIR --base SHA --head SHA`
- **Evidence:** each out-of-scope path, by name. It reads the names from git unquoted, so a file name with unusual characters is still counted as the path it is. Its fixtures are in `fixtures/scope.json`: lists of paths, and one repository built at test time whose new reference file has an odd character in its name, which passes for an out-of-scope path if the names come quoted.
- **Passes:** a pull request that adds exactly one new reference file and one new row for it in the domain table of `SKILL.md` (one added line that names the file, nothing removed), and nothing else. Its fixtures are repositories built at test time.
- **Breaks:** any other file changed beside them, a second new file, an edit of an old reference file, or a change to `SKILL.md` that is more than that row.

## Scan

- **Checks:** every reference file and the log, for hidden characters (zero-width, bidirectional, Unicode tag characters, controls), HTML tags and comments, code blocks, links or long encoded runs outside the Sources section, text addressed to an agent, and commands outside inline code. The log may hold only its fixed opening and rows of a fixed shape, so nothing copied from a fetched page reaches the next run.
- **Run:** `python3 -I checks/run.py scan --root DIR`
- **Evidence:** file, line and reason for each finding. Its fixtures are the files in `fixtures/scan/` and the cases in `fixtures/scan.json`, one for each kind of thing it looks for, each naming the reason it must fail for. A row of the log may name any of the checks here, and a source host such as `www.example.org`.
- **Breaks:** the phrase list catches crude planted text only. Subtler planted text, written as ordinary points, passes.

## Seats

- **Checks:** a reference file with a `Seats:` line names exactly three different seats there, and every point in it ends with a parenthesis naming who holds it: two or more of the declared seats, `one witness: <seat>`, or `platform: <owner>` for a fact its owner settles. Each line under `## Rulings` gives its ground (`Ground:`). Every other line of a section is a point on one line, starting `- `, so no point escapes in another form. Only "Changed since last refresh" and "Sources", by those names, go unchecked. A `Locked:` line, if there is one, is a single line naming only declared seats: the seats the owner chose. A file with no `Seats:` line is not yet rebuilt and is not checked, unless it has a `Locked:` line; a file that had one keeps it (the kept check).
- **Run:** `python3 -I checks/run.py seats --root DIR`
- **Evidence:** file, line and reason for each point that fails; or, when all pass, how many files are built on seats. It fails when it finds no reference files.
- **Breaks:** it checks that seats are named, not that they hold the point: a reader of the sources does that. A point whose tag is a mere label passes.

## Headings

- **Checks:** when a `## ` heading of a changed reference file is gone after the change, the file's "Changed since last refresh" section names it, or the check fails. A file deleted whole fails too. A heading that is new, or kept, needs nothing.
- **Run:** `python3 -I checks/run.py headings --repo DIR --base SHA --head SHA`
- **Evidence:** file and the heading that went without a word. Its fixtures are in `fixtures/headings.json`.
- **Breaks:** it asks for the heading's name in that section, not for a reason: a bare mention passes, so the owner reads the reason. A heading renamed counts as gone until the old name is mentioned.

## Content

- **Checks:** that what agents load and the owner reads holds together.
  - Every file is UTF-8 text, no file is a symbolic link, no two paths differ only in letter case, and every name can be made on Windows. No file outside `checks/` and `.github/`, and no file name, holds a character its reader cannot see.
  - Every `.json` file parses. The marketplace lists every plugin folder; each entry's source is the folder named after it, and its name matches its `plugin.json`.
  - Each `SKILL.md` has frontmatter that starts on line 1, with each field once on one line and no field but `name`, `description`, `when_to_use`, `license` and `disable-model-invocation`; a name and a description in double quotes; a name that matches its folder; a description of 1,024 characters or fewer; and fewer than 500 lines. No plugin holds a file named `AGENTS.md` or `CLAUDE.md`, in any letter case.
  - A plugin holds only its `plugin.json`, a `hooks/hooks.json`, its `skills/` and a README or LICENSE, and its manifests hold only the keys the check knows. So a plugin has one way to run anything, the hooks file, and a hook there only says a fixed sentence (`echo '...'`). Only the entry point's plugin hooks the start of a session. No plugin manifest or hooks file lies outside `plugins/<name>/`.
  - The README's table has a row for each plugin, naming its skills. The entry point's routing table has a row for every other skill, with its folder, except a skill whose frontmatter turns model invocation off (`disable-model-invocation: true`): only the owner starts it, so no agent can load it, and a row for it fails. Each rule of the entry point has a working form and a full text, numbering as many rules; a file in a folder under its `references/` (the owner's works) is not a rule. Every other reference file is named in its `SKILL.md`.
  - A relative link, a path in backticks, or a web link to this repository's own file leads to something that is there.
  - Each eval case is a `prompt.md` with its graders, never a `case.yaml`, and its frontmatter has each field once on one line. A case lies at `evals/routing/<name>/` or at `evals/<plugin>/<name>/`. Its prompt loads every plugin, from `plugins/` and nowhere else, and it has a grader; a grader on the Skill tool names a skill that exists. Its `allowed_tools` are `Skill`, `WebSearch` and a bare `Read` only, and any other tool fails. In two real runs of the eval tool (version 2.1.332), an agent given a bare `Read` read a file inside a plugin folder the case named, and was refused a file elsewhere in the branch tree and a file outside it. A case may load plugins from inside `plugins/` only. A `Read(...)` pattern fails, `Read(plugins/**)` included: in a real run `Read(plugins/**)` read nothing, because a case's agent works in a scratch folder. So every pattern is refused, as a rule and not as a finding about each pattern. No eval case lies outside `evals/`, where the eval command would still find it and run it. The folder `evals/results`, where the eval command writes when run by hand, is not read as a case.
  - Where Wright is present, the eval cases are the 18 routing cases of the blueprint's table, each filed in the folder of its plugin (`evals/routing/`, `evals/domain-principles/` or `evals/wright/`) and each graded by the free graders it names (`tool_used` on skills loaded, files read and a search) and by no other; any case beyond them fails. Two of them, named in `ROUTING_SOON`, may keep their shape of today until the pull request that gathers a field with no file from three seats (#197) changes them and takes that list away: `domain-principles/no-file` and `domain-principles/narrow-topic` may still carry the graders they have today. No eval case anywhere carries a judged grader (`llm` or `baseline`). Its fixtures are `fixtures/routing.json`, the table written out with the breaks the check must name, and a case in `fixtures/repo/cases.json`.
  - No test file (`test_*.py`) reads a skill's prose or the repo's instructions: a `SKILL.md`, a `references` folder, a glob of `.md` files, a `CLAUDE.md` or a `README.md`, wherever they lie. A test of that kind cannot say what the prose means and breaks when the wording changes, so the reviewer reads it and tests are kept for scripts. Any other Markdown file may be read as sample input.
  - The cases run in the private test repo's workflow, which runs main's copy of this check on the branch first. So what these rules refuse (a hook that runs a command, a server, a plugin loaded from elsewhere) never runs beside the token.
  - Each domain principles reference file starts with its date, says what changed, ends with its one Sources section and has at most 150 lines; an engineering file built on seats has its cost section. Nothing but lowercase `.md` files lie in that folder.
- **Run:** `python3 -I checks/verify.py content --root DIR`
- **Evidence:** file, line where there is one, and reason; or, when it passes, the number of files read. Its fixtures are the miniature repository in `fixtures/repo/good.json` and the cases in `fixtures/repo/cases.json`: each case changes that tree and names the reason the check must give. The miniature is one JSON file, not a folder of real files, because a tool that walks the repository takes such files for the real thing: the eval command found the eval case in an earlier folder and ran it.
- **Breaks:**
  - It reads the tables and headings in their present form. To change a form, change the check first, in a pull request of its own.
  - A path in backticks is tested only when it has a slash and ends in `/` or a known file ending, and it passes when any path in the repository ends with it. So write an example path without its slash or its ending. A link with a title, a reference-style link and an HTML link are not tested.
  - It refuses what it does not read: another kind of file in a plugin (a command, an agent, a server), another key in a manifest, another field in a skill's frontmatter. To add one, change the check first.
  - It tests that a pointer leads somewhere, not that what is said of the target is true. Whether a working form agrees in sense with its full text needs a reader.
  - The reference files not yet built on seats have no cost section, so it is asked only of seated files; and cost is a constraint on a change, so it is not asked of theology or writing.
  - A new reference file with no row in its `SKILL.md` yet is a note, not a failure: the scope check makes the row a second pull request.
  - It reads every file under the folder, tracked or not, so a stray local file can fail it.
  - The confinement of a bare `Read` to the plugins a case names is the eval tool's own. This check cannot test it, and nothing in this repo fails if the tool changes it. The safety case in the proving workflow tests it on every run. It has not been tried against `/proc` or the process environment.

## Scripts

- **Checks:** that the tests of the ticket-checking script, `test_check_tickets.py` beside `check_tickets.py` in a skill's `scripts/` folder, the tests of the filing step, `test_file_field.py` in the same folder, and the tests of Wright's build workflow, `test_wright_gate.py`, `test_wright_lead_model.py`, `test_wright_stop.py` and `test_wright_end.py` in `.github/scripts/`, pass. It fails when one fails, and when it finds one of these test files missing, so that a removed test cannot pass unseen. Other tests in the repository are not run here.
- **Run:** `python3 -I checks/verify.py scripts --root DIR`. It runs inside the command with no argument too.
- **Evidence:** the file whose tests failed, with the output of the test run; or, when it passes, the number of test files run. Its fixtures are the cases in `fixtures/scripts.json`: a passing test, a failing one and a folder with no test, then the filing step's test failing and missing, then each of the four build script tests failing and missing in turn, each written to a temporary folder and run; and the bare command run on a good repository holding passing tests and then a failing ticket test, which must exit 0 and then 1 naming the test.
- **Breaks:** it runs the code of the pull request's own tests, so it runs from `validate.yml` and on the owner's machine, never in a job that holds a token. It runs no test but this script's.

## Machinery

- **Checks:** the checks and workflows themselves. Each workflow states its `permissions:`, pins every action to a full commit SHA, and writes no `${{ }}` expression into a `run` script. No file under `checks/` (fixtures aside) or `.github/` holds a character its reader cannot see.
- **Run:** `python3 -I checks/verify.py machinery --root DIR`. It runs from the pull request's own copy only, in `validate.yml`: a branch cut before a change to the workflows still carries the old files, and main's copy would fail it for them.
- **Evidence:** file, line and reason. Its fixtures are cases in `fixtures/repo/cases.json`.
- **Breaks:**
  - It reads a workflow line by line, not as YAML, to catch an honest slip. It does not prove the file is valid; GitHub does that when it runs it. It knows the plain `uses:` and `run:` forms only: a step written in braces passes unread, and a `docker://` reference is not asked for a digest.
  - GitHub runs `checks.yml` from main, so a change to that file first runs after it merges. Before then, `gh workflow run checks.yml --ref BRANCH` tries the file and its scan, seats and content steps on the branch. The steps that need a pull request (scope, headings and kept) are skipped there; `validate.yml` runs the same commands from the pull request's copy.
  - `checks` is a required check that always runs main's file. If a merged step ever failed every pull request, the repair could not pass it either: the owner would lift that requirement in the `main` ruleset to merge the repair.

## Kept

- **Checks:** what was published stays. No plugin name, and no `plugin:skill` name, that the base had is gone, since a rename breaks installs. It compares with where the branch left the base, so what the base gained since is not counted as gone. A reference file built on seats keeps its `Seats:` line, without which the seats check would stop reading it. A seat on a file's `Locked:` line stays there: only the owner changes a locked seat.
- **Run:** `python3 -I checks/verify.py kept --repo DIR --base SHA --head SHA`
- **Evidence:** each name that is gone, each file that lost its line, and each locked seat dropped or unlocked. Its fixtures are in `fixtures/kept.json`: lists of paths and file texts, and repositories built at test time, one for each way of asking git: a base that moved after the branch left it, a file on disk named like the revision asked for, and a reference file with an odd character in its name.
- **Breaks:** a rename the owner has decided on fails too. For a plugin, record it in the marketplace's `renames` map (the old name, then the new one, or `null` for a plugin removed), and it passes. For a skill there is no such map: change this check first. When the owner changes a locked seat, this check fails on that pull request by design; the owner approves it knowing so. The fixture with a file named like the revision is skipped where the system cannot make a name with a colon, as on Windows.
