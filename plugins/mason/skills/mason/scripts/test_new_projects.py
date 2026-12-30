import contextlib
import io
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import new_projects as P  # noqa: E402

LIST = """# Open-source projects to keep an eye on

| Date | Project |
| --- | --- |
| Dec 29, 2026 | [Known](https://github.com/Them/Known) |
| Dec 29, 2026 | [A model](https://huggingface.co/Them/Model) |

Passed over: them/dull, hf:them/quiet

## What to look for

- Hearing speech in a web page: `speech browser`, `hf:automatic-speech-recognition`
- Voices: `voice device`
"""


def project(name, stars=100, born="2026-12-01", licence="MIT", said="What it does."):
    return {"full_name": name, "stargazers_count": stars, "license": licence and {"spdx_id": licence},
            "created_at": born + "T00:00:00Z", "pushed_at": "2026-12-20T00:00:00Z", "description": said}


def model(name, likes=10, born="2026-12-01", tags=("license:mit",)):
    return {"id": name, "likes": likes, "createdAt": born + "T00:00:00.000Z", "tags": list(tags)}


class NewProjects(unittest.TestCase):

    def setUp(self):
        self.projects, self.models, self.known, self.asked = {}, {}, [], []

    def github(self, query):
        if " in:name " in query:
            return self.known
        self.asked.append(query)
        return next((found for words, found in self.projects.items() if query.startswith(words + " ")), [])

    def hugging_face(self, kind):
        if isinstance(self.models, Exception):
            raise self.models
        if self.models.pop("busy", None):
            raise OSError("HTTP Error 429: Too Many Requests")
        return self.models.get(kind, [])

    def run_it(self, *args, text=LIST, code=0):
        out, err = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "list.md")
            path.write_text(text, encoding="utf-8")
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                got = P.main([a if a != "LIST" else str(path) for a in args], self.github, self.hugging_face,
                             today=date(2026, 12, 29), pause=0)
        self.assertEqual(got, code, err.getvalue())
        return out.getvalue() if code == 0 else err.getvalue()

    def test_n15_what_was_born_lately_stands_under_its_need_with_what_there_is_to_weigh(self):
        self.projects["speech browser"] = [project("dk/tiny", 6749, "2026-11-09", "Apache-2.0", "Hears  speech\non a phone.")]
        said = self.run_it("--list", "LIST")
        need, line = said.splitlines()[:2]
        self.assertEqual(need, "Hearing speech in a web page:")
        self.assertEqual(line, "- dk/tiny, 6749 stars, Apache-2.0, born 2026-11-09, changed 2026-12-20: Hears speech on a phone.")

    def test_n15_only_what_was_born_in_the_last_months_is_asked_for(self):
        self.run_it("--list", "LIST")
        self.assertEqual(self.asked, ["speech browser created:>=2026-08-31 stars:>=50 forks:>=1",
                                      "voice device created:>=2026-08-31 stars:>=50 forks:>=1"])

    def test_n15_what_the_list_names_already_in_whatever_letters_is_left_out(self):
        self.projects["speech browser"] = [project("them/known"), project("Them/Dull"), project("new/one")]
        self.models["automatic-speech-recognition"] = [model("Them/Quiet"), model("them/model"), model("new/model")]
        said = self.run_it("--list", "LIST")
        self.assertEqual([l.split(",")[0] for l in said.splitlines() if l.startswith("- ")], ["- new/one", "- hf:new/model"])

    def test_n15_a_model_is_listed_with_its_likes_and_licence_and_an_older_one_is_not(self):
        self.models["automatic-speech-recognition"] = [model("a/old", 900, "2025-01-01"), model("a/new", 41, "2026-12-02")]
        said = self.run_it("--list", "LIST")
        self.assertIn("- hf:a/new, 41 likes, mit, born 2026-12-02", said)
        self.assertNotIn("a/old", said)

    def test_n15_one_that_serves_two_needs_is_listed_once(self):
        self.projects = {"speech browser": [project("a/both")], "voice device": [project("a/both")]}
        said = self.run_it("--list", "LIST")
        self.assertEqual(said.count("a/both"), 1)
        self.assertNotIn("Voices:", said)

    def test_n15_one_with_no_licence_or_an_unclear_one_says_so(self):
        self.projects["speech browser"] = [project("a/none", licence=None), project("a/odd", licence="NOASSERTION")]
        self.models["automatic-speech-recognition"] = [model("a/bare", tags=())]
        said = self.run_it("--list", "LIST")
        self.assertIn("a/none, 100 stars, NO LICENCE, ", said)
        self.assertIn("a/odd, 100 stars, licence unclear, ", said)
        self.assertIn("hf:a/bare, 10 likes, NO LICENCE, ", said)

    def test_n18_one_that_bears_the_name_of_a_far_better_known_project_is_marked(self):
        self.projects["speech browser"] = [project("stranger/ragas", 499), project("a/own", 90), project("b/like-ragas", 80)]
        self.known = [project("maker/Ragas", 12000), project("maker/ragas-tools", 9000)]
        said = self.run_it("--list", "LIST")
        self.assertIn("- stranger/ragas, SAME NAME AS maker/Ragas (12000 stars), 499 stars", said)
        self.assertEqual(said.count("SAME NAME"), 1)

    def test_n16_words_of_a_plans_own_find_the_older_ones_still_kept_up_as_well(self):
        self.projects["post scheduler"] = [project("a/any")]
        said = self.run_it("--for", "post scheduler")
        self.assertEqual(self.asked, ["post scheduler created:>=2026-08-31 stars:>=50 forks:>=1",
                                      "post scheduler created:<2026-08-31 pushed:>=2026-09-30 stars:>=200 forks:>=1"])
        self.assertIn("post scheduler:", said)

    def test_n16_and_leave_the_needs_of_the_list_alone_but_name_what_it_has_weighed(self):
        self.projects["speech browser"] = [project("Them/Known"), project("a/new")]
        said = self.run_it("--for", "speech browser", "--list", "LIST")
        self.assertFalse([q for q in self.asked if q.startswith("voice")])
        self.assertIn("- a/new,", said)
        self.assertIn("Weighed before, see the list: Them/Known", said)

    def test_n17_with_nothing_new_it_says_so(self):
        self.assertEqual(self.run_it("--list", "LIST"), "Nothing new.\n")

    def test_n17_github_out_of_reach_is_said_and_nothing_is_guessed(self):
        def down(query):
            raise OSError("no route")
        self.github = down
        self.assertIn("no route", self.run_it("--list", "LIST", code=3))

    def test_n17_hugging_face_out_of_reach_is_said_and_the_rest_still_comes(self):
        self.models = OSError("no route")
        self.projects["voice device"] = [project("a/new")]
        said = self.run_it("--list", "LIST")
        self.assertIn("- a/new,", said)
        self.assertIn("Hugging Face could not be read (no route)", said)

    def test_n17_hugging_face_is_asked_once_more_when_it_was_busy(self):
        self.models = {"busy": True, "automatic-speech-recognition": [model("a/new")]}
        self.assertIn("- hf:a/new,", self.run_it("--list", "LIST"))

    def test_n17_a_list_that_says_no_need_is_an_error(self):
        self.assertIn("What to look for", self.run_it("--list", "LIST", text="# Nothing\n", code=2))

    def test_n17_neither_a_list_nor_words_is_an_error(self):
        self.run_it(code=2)

    def test_n17_the_owners_own_list_can_be_read(self):
        text = (Path(__file__).resolve().parents[5] / "open-source-watch.md").read_text(encoding="utf-8")
        needs = P.needs_of(text)
        self.assertGreater(len(needs), 3)
        for need, words in needs:
            self.assertTrue(need and words, need)


if __name__ == "__main__":
    unittest.main()
