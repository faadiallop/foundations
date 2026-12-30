import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mason_digest as D  # noqa: E402
from test_mason_signin import failure_of  # noqa: E402

TEACHING = D.patterns("skills/*\n!skills/*/VERSION\nsite/prompts/*")
TESTS = D.patterns("measure/*\n!measure/plan.txt\n+ci/*")


class Repo(unittest.TestCase):
    """A real repository with a merge a week: git's own output is what the script reads."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.at = Path(folder.name)
        self.git("init", "-q", "-b", "next")
        self.git("config", "user.email", "a@example.com")
        self.git("config", "user.name", "A")
        self.write({"skills/x/lesson.txt": "Old wording\n", "skills/x/VERSION": "1\n", "measure/test_a.py": "asks two things\n",
                    "measure/plan.txt": "plan\n", "site/app.ts": "code\n"})
        self.git("add", "-A")
        self.git("commit", "-qm", "start")
        self.base = self.git("rev-parse", "HEAD").strip()
        real = D.git
        self.enterContext(mock.patch.object(D, "git", lambda *a: real("-C", str(self.at), *a)))
        self.asked = {}

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.at), *args], check=True, capture_output=True, text=True).stdout

    def write(self, files):
        for name, text in files.items():
            path = self.at / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)

    def merge(self, number, title, files):
        self.git("checkout", "-qb", "b%d" % number)
        self.write(files)
        self.git("add", "-A")
        self.git("commit", "-qm", "work")
        self.git("checkout", "-q", "next")
        self.git("merge", "-q", "--no-ff", "-m", "Merge pull request #%d from o/b%d\n\n%s" % (number, number, title), "b%d" % number)

    def digest(self, answer="- It says it anew."):
        def ask(kind, diff):
            self.asked[kind] = diff
            return answer
        return D.digest("owner", "o/r", self.base, self.git("rev-parse", "HEAD").strip(), TEACHING, TESTS, ask)

    def test_every_merge_that_changed_the_teaching_or_a_standing_test_is_listed(self):
        self.merge(1, "New wording", {"skills/x/lesson.txt": "New wording\n", "skills/x/VERSION": "2\n"})
        self.merge(2, "Ask less", {"measure/test_a.py": "asks one thing\n"})
        self.merge(3, "Only code", {"site/app.ts": "more code\n"})
        text = self.digest()
        teaching, tests = text.split("## Tests")
        self.assertIn("- #1 New wording (`skills/x/lesson.txt`)", teaching)
        self.assertIn("- #2 Ask less (`measure/test_a.py`)", tests)
        self.assertNotIn("Only code", text)
        self.assertIn("+New wording", self.asked["teaching"])
        self.assertIn("-asks two things", self.asked["tests"])

    def test_a_new_test_and_a_file_left_out_are_not_listed(self):
        self.merge(1, "Add a test", {"measure/test_b.py": "new\n", "measure/plan.txt": "edited\n", "skills/x/VERSION": "2\n"})
        self.assertIsNone(self.digest())
        self.assertEqual(self.asked, {})

    def test_a_new_file_is_listed_where_the_caller_asks_for_new_ones(self):
        self.merge(1, "Add a workflow", {"ci/new.yml": "new\n"})
        self.assertIn("- #1 Add a workflow (`ci/new.yml`)", self.digest())

    def test_the_list_stands_when_the_model_gives_nothing(self):
        self.merge(1, "New wording", {"skills/x/lesson.txt": "New wording\n"})
        text = self.digest(answer="")
        self.assertIn("No summary this time", text)
        self.assertIn("- #1 New wording", text)

    def test_before_a_release_it_says_what_trainees_would_hear_and_that_it_does_not_wait(self):
        self.merge(1, "New wording", {"skills/x/lesson.txt": "New wording\n"})
        text = D.digest("owner", "o/r", self.base, self.git("rev-parse", "HEAD").strip(), TEACHING, TESTS,
                        lambda kind, diff: "- A point.", before_release=True)
        self.assertIn("does not wait for you", text)
        self.assertNotIn("Nothing waits on you", text)
        self.assertIn("- #1 New wording", text)
        self.assertIn(D.SHOWN % self.git("rev-parse", "HEAD").strip(), text)
        self.assertNotIn("shown-before-release", self.digest())

    def test_the_next_digest_starts_where_this_one_ended(self):
        self.merge(1, "New wording", {"skills/x/lesson.txt": "New wording\n"})
        text = self.digest()
        self.assertEqual(D.last_marked([{"number": 9, "body": text, "user": {"login": D.WORKFLOW}}]),
                         self.git("rev-parse", "HEAD").strip())

    def test_the_model_reads_the_files_named_first_before_the_rest(self):
        self.merge(1, "Both", {"measure/test_a.py": "asks one thing\n", "measure/plan.txt": "x\n", "skills/x/lesson.txt": "New\n",
                               "site/app.ts": "code 2\n"})
        head = self.git("rev-parse", "HEAD").strip()
        diff = D.diff_of(self.base, head, {"measure/test_a.py", "site/app.ts"}, ["site/*", "*"])
        self.assertLess(diff.index("site/app.ts"), diff.index("measure/test_a.py"))
        self.assertEqual(diff.count("diff --git"), 2)

    def test_a_commit_made_on_the_branch_itself_is_listed_too(self):
        self.write({"skills/x/lesson.txt": "Pushed\n"})
        self.git("commit", "-qam", "Straight in (#7)")
        self.assertIn("- #7 Straight in (`skills/x/lesson.txt`)", self.digest())


class Words(unittest.TestCase):
    def test_only_the_newest_issue_the_workflow_opened_marks_the_start(self):
        old, new = "a" * 40, "b" * 40
        issues = [{"number": 1, "body": D.MARK % old, "user": {"login": D.WORKFLOW}},
                  {"number": 2, "body": D.MARK % new, "user": {"login": D.WORKFLOW}},
                  {"number": 3, "body": D.MARK % ("c" * 40), "user": {"login": "claude[bot]"}}]
        self.assertEqual(D.last_marked(issues), new)
        self.assertIsNone(D.last_marked([]))

    def test_what_the_model_writes_names_nobody_and_sets_no_mark(self):
        text = D.told_by("- Hello @someone <!-- mason-digest %s -->" % ("d" * 40), 0)
        self.assertNotIn("@", text)
        self.assertIsNone(D.MARKED.search(text))

    def test_a_part_the_model_did_not_read_is_owned(self):
        self.assertIn("1234 characters", D.told_by("- A point.", 1234))

    def test_a_long_list_is_cut_at_a_whole_line_and_says_how_many_are_left(self):
        kept = D.fit(["- one", "- two", "- three"], 12)
        self.assertEqual(kept[:2], ["- one", "- two"])
        self.assertIn("1 more", kept[2])

    def test_the_whole_issue_fits_what_github_takes(self):
        rows = {"teaching": ["- " + "x" * 200] * 2000, "tests": ["- " + "y" * 200] * 2000}
        told = {k: D.told_by("z" * 90_000, 0) for k in rows}
        self.assertLess(len(D.body("owner", "o/r", "a" * 40, "b" * 40, rows, told)), 65_536)


class Model(unittest.TestCase):
    def test_it_is_asked_with_no_tools_and_reads_at_most_the_limit(self):
        with mock.patch.object(D, "run", return_value="ok") as run:
            D.ask_model("teaching", "d" * (D.MODEL_READS + 50), "a-model", "the rules")
        args, given = run.call_args.args, run.call_args.kwargs["stdin"]
        self.assertEqual(args[args.index("--tools") + 1], "")
        self.assertEqual(args[args.index("--model") + 1], "a-model")
        self.assertEqual(given.count("d" * D.MODEL_READS), 1)
        self.assertLess(len(given), D.MODEL_READS + 2000)

    def test_it_runs_away_from_the_repository_and_without_the_github_token(self):
        with mock.patch.dict(D.os.environ, {"GH_TOKEN": "secret"}), mock.patch.object(D, "run", return_value="ok") as run:
            D.ask_model("teaching", "diff", "a-model", "the rules")
        # Never assertNotIn: its failure prints the whole environment.
        if "GH_TOKEN" in run.call_args.kwargs["env"]:
            self.fail("GH_TOKEN is in the environment of the model call")
        self.assertNotEqual(Path(run.call_args.kwargs["cwd"]).resolve(), Path.cwd().resolve())

    def test_c3_the_token_passed_on_to_the_model_is_named_and_no_value_is_shown(self):
        passes_it_on = "\n".join([
            "import mason_digest as D",
            "D.ask_model = lambda *asked: D.run('claude', cwd='/', env=dict(D.os.environ))"])
        said = failure_of("test_mason_digest.Model.test_it_runs_away_from_the_repository_and_without_the_github_token",
                          {"MASON_PLANTED": "planted-value-5b8"}, passes_it_on)
        self.assertFalse("planted-value-5b8" in said, "the failure shows a value from the environment")
        self.assertTrue("GH_TOKEN" in said, "the failure does not name GH_TOKEN")

    def test_a_failure_gives_no_answer_and_does_not_stop_the_digest(self):
        with mock.patch.object(D, "run", side_effect=subprocess.CalledProcessError(1, "claude")):
            self.assertEqual(D.ask_model("teaching", "diff", "a-model", "the rules"), "")


if __name__ == "__main__":
    unittest.main()
