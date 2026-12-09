"""Tests for library.py, against a fake GitHub. Run: python3 -m unittest discover -s <this folder>"""

import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import library as L  # noqa: E402

REPO = "owner/library"
OWNER = "owner"
APP = {"slug": "claude"}
PULLS = f"repos/{REPO}/pulls?state=all&per_page=100"
BRANCHES = f"repos/{REPO}/branches?per_page=100"
DIRECTIONS = f"repos/{REPO}/issues?state=open&labels=direction&per_page=100"
FOCUSED = f"repos/{REPO}/issues?state=open&labels=focus&per_page=100"


def pr(number, ref, state="open", merged=False, body="", title=None):
    return {"number": number, "html_url": f"https://github.com/{REPO}/pull/{number}",
            "head": {"ref": ref}, "state": state, "title": title or ref,
            "merged_at": "2026-12-05T00:00:00Z" if merged else None, "body": body}


def comment(cid, body, by_app=False, login=OWNER, at="2026-12-05T10:00:00Z"):
    return {"id": cid, "body": body, "user": {"login": login}, "created_at": at,
            "html_url": f"https://github.com/{REPO}/pull/1#c{cid}",
            "performed_via_github_app": APP if by_app else None}


def direction(number, at, title="A direction", body="the owner's words"):
    return {"number": number, "title": title, "body": body, "created_at": at,
            "html_url": f"https://github.com/{REPO}/issues/{number}"}


class Fake:
    """Maps a REST path to a response; a path not listed is a 404."""

    def __init__(self, routes):
        self.routes = routes

    def __call__(self, path, paginate=False, raw=False):
        if path in self.routes:
            value = self.routes[path]
            if isinstance(value, Exception):
                raise value
            return value
        raise L.NotFound(path)


def routes(pulls=(), branches=(), directions=(), focus=(), **extra):
    r = {
        f"repos/{REPO}": {"owner": {"login": OWNER}, "default_branch": "main"},
        f"repos/{REPO}/contents/framework/starting?ref=main": [{"type": "file", "name": "thesis.md"}],
        PULLS: list(pulls),
        BRANCHES: [{"name": "main"}] + [{"name": b} for b in branches],
        DIRECTIONS: list(directions),
        FOCUSED: list(focus),
    }
    for p in pulls:  # every pull request starts with no comments
        for path in (f"repos/{REPO}/issues/{p['number']}/comments", f"repos/{REPO}/pulls/{p['number']}/comments",
                     f"repos/{REPO}/pulls/{p['number']}/reviews"):
            r.setdefault(path, [])
    r.update(extra)
    return r


def status(r, **kw):
    return L.status(Fake(r), REPO, **kw)


class Errors(unittest.TestCase):
    def test_unreachable_repo(self):
        out = L.status(Fake({}), REPO)
        self.assertEqual(out["mode"], "error")
        self.assertIn("attach", out["note"])

    def test_no_starting_papers(self):
        r = routes()
        del r[f"repos/{REPO}/contents/framework/starting?ref=main"]
        out = status(r)
        self.assertEqual(out["mode"], "error")
        self.assertIn("starting papers", out["note"])

    def test_rate_limit(self):
        r = routes()
        r[PULLS] = L.RateLimited("pulls")
        original, L.gh = L.gh, Fake(r)
        try:
            buf = StringIO()
            with redirect_stdout(buf):
                L.main(["status", "--repo", REPO])
            self.assertIn('"mode": "error"', buf.getvalue())
            self.assertIn("rate limit", buf.getvalue())
        finally:
            L.gh = original


class Writing(unittest.TestCase):
    def test_first_paper_follows_the_oldest_direction(self):
        out = status(routes(directions=[direction(9, "2026-12-04T09:00:00Z"), direction(4, "2026-12-03T09:00:00Z")]))
        self.assertEqual(out["mode"], "write")
        self.assertEqual(out["batch"], {"number": 1, "written": 0, "papers": []})
        self.assertEqual(out["next_id"], "P001")
        self.assertEqual(out["next_direction"]["number"], 4)
        self.assertEqual([d["number"] for d in out["directions"]], [9, 4])
        self.assertEqual(out["declined"], [])

    def test_no_directions_means_the_agents_choice(self):
        self.assertIsNone(status(routes())["next_direction"])

    def test_pull_requests_are_not_directions(self):
        d = direction(5, "2026-12-01T00:00:00Z")
        d["pull_request"] = {}
        out = status(routes(directions=[d]))
        self.assertIsNone(out["next_direction"])
        self.assertEqual(out["directions"], [])

    def test_other_pull_requests_are_not_papers(self):
        out = status(routes(pulls=[pr(1, "setup-library", state="closed", merged=True)]))
        self.assertEqual(out["batch"]["number"], 1)
        self.assertEqual(out["next_id"], "P001")

    def test_a_direction_served_this_batch_waits_for_the_next(self):
        pulls = [pr(3, "batch-1/P001-rest", body="**Direction:** #4"), pr(4, "batch-1/P002-keys")]
        out = status(routes(pulls=pulls, directions=[direction(4, "2026-12-01T00:00:00Z"),
                                                     direction(8, "2026-12-02T00:00:00Z")]))
        self.assertEqual(out["mode"], "write")
        self.assertEqual(out["batch"]["written"], 2)
        self.assertEqual([(p["id"], p["direction"]) for p in out["batch"]["papers"]],
                         [("P001", 4), ("P002", None)])
        self.assertEqual(out["next_direction"]["number"], 8)
        self.assertEqual(out["next_id"], "P003")
        pulls.append(pr(5, "batch-1/P003-x", body="**Direction:** #8"))
        out = status(routes(pulls=pulls, directions=[direction(4, "2026-12-01T00:00:00Z"),
                                                     direction(8, "2026-12-02T00:00:00Z")]))
        self.assertIsNone(out["next_direction"])

    def test_one_paper_a_batch_stays_the_agents_own(self):
        pulls = [pr(1, "batch-1/P001-a", body="Direction: #1"), pr(2, "batch-1/P002-b", body="Direction: #2")]
        r = routes(pulls=pulls, directions=[direction(n, f"2026-12-0{n}T00:00:00Z") for n in (1, 2, 3)],
                   **{f"repos/{REPO}/contents/PLAN.md?ref=main": "- Batch size: 3\n"})
        out = status(r)
        self.assertEqual(out["mode"], "write")
        self.assertIsNone(out["next_direction"])  # the last slot is the agent's own

    def test_least_recently_served_direction_goes_first(self):
        pulls = [pr(n, f"batch-1/P00{n}-x", state="closed", merged=True,
                    body="Direction: #1" if n == 1 else "") for n in range(1, 6)]
        out = status(routes(pulls=pulls, directions=[direction(1, "2026-12-01T00:00:00Z"),
                                                     direction(2, "2026-12-03T00:00:00Z")]))
        self.assertEqual(out["batch"]["number"], 2)
        self.assertEqual(out["next_direction"]["number"], 2)  # never served, though newer
        self.assertEqual({d["number"]: d["last_batch"] for d in out["directions"]}, {1: 1, 2: 0})

    def test_open_papers_carry_their_question_and_thesis(self):
        body = "**Question:** What does the firmament divide?\n**Thesis:** Heaven from earth.\n**Direction:** #4"
        pulls = [pr(3, "batch-1/P001-firmament", body=body, title="P001: The Firmament"),
                 pr(2, "batch-1/P000-old", state="closed", merged=True, body="**Question:** Old?")]
        out = status(routes(pulls=pulls))
        self.assertEqual(out["open_papers"], [{"id": "P001", "pull": 3, "title": "P001: The Firmament",
                                               "question": "What does the firmament divide?",
                                               "thesis": "Heaven from earth."}])

    def test_next_id_counts_approved_papers_on_main(self):
        r = routes(pulls=[pr(9, "batch-1/P002-x", state="closed", merged=True)],
                   **{f"repos/{REPO}/contents/papers?ref=main": [
                       {"type": "file", "name": "P001-a.md"}, {"type": "file", "name": "P002-x.md"}]})
        self.assertEqual(status(r)["next_id"], "P003")

    def test_full_batch_with_one_open_begins_the_next(self):
        pulls = [pr(n, f"batch-1/P00{n}-x", state="closed", merged=True) for n in range(1, 5)]
        pulls.append(pr(5, "batch-1/P005-x"))
        out = status(routes(pulls=pulls))
        self.assertEqual(out["mode"], "write")
        self.assertEqual(out["batch"], {"number": 2, "written": 0, "papers": []})
        self.assertEqual(out["next_id"], "P006")

    def test_a_closed_paper_frees_its_place(self):
        pulls = [pr(n, f"batch-1/P00{n}-x") for n in (1, 2, 3, 5)]
        pulls.append(pr(4, "batch-1/P004-x", state="closed", body="**Direction:** #4"))
        out = status(routes(pulls=pulls, directions=[direction(4, "2026-12-01T00:00:00Z")]))
        self.assertEqual(out["mode"], "write")
        self.assertEqual(out["batch"]["number"], 2)
        self.assertEqual(out["next_id"], "P006")
        self.assertEqual(out["next_direction"]["number"], 4)

    def test_papers_awaiting_review_across_batches_wait(self):
        pulls = [pr(n, f"batch-1/P00{n}-x") for n in (1, 2, 3, 5)]
        pulls.append(pr(4, "batch-1/P004-x", state="closed"))
        pulls.append(pr(6, "batch-2/P006-x"))
        out = status(routes(pulls=pulls))
        self.assertEqual(out["mode"], "wait")

    def test_reviewed_batch_begins_the_next_and_lists_refusals(self):
        pulls = [pr(n, f"batch-1/P00{n}-x", state="closed", merged=True) for n in range(1, 5)]
        pulls.append(pr(5, "batch-1/P005-x", state="closed", title="P005: A refused paper"))
        r = routes(pulls=pulls, **{f"repos/{REPO}/issues/5/comments": [
            comment(51, "This misreads Hebrews 4."), comment(52, "agent note", by_app=True)]})
        out = status(r)
        self.assertEqual(out["mode"], "write")
        self.assertEqual(out["batch"], {"number": 2, "written": 0, "papers": []})
        self.assertEqual(out["next_id"], "P006")
        self.assertEqual(out["declined"], [{"pull": 5, "title": "P005: A refused paper",
                                            "url": f"https://github.com/{REPO}/pull/5",
                                            "owner_said": ["This misreads Hebrews 4."]}])

    def test_batch_size_comes_from_plan(self):
        pulls = [pr(n, f"batch-1/P00{n}-x") for n in range(1, 4)]
        r = routes(pulls=pulls, **{f"repos/{REPO}/contents/PLAN.md?ref=main": "- Batch size: 3\n"})
        out = status(r)
        self.assertEqual(out["batch_size"], 3)
        self.assertEqual(out["mode"], "wait")

    def test_half_a_batch_is_owed_to_uncovered_subjects(self):
        size = {f"repos/{REPO}/contents/PLAN.md?ref=main": "- Batch size: 4\n"}
        out = status(routes(**size))
        self.assertEqual((out["new_territory_owed"], out["next_territory"]), (2, "any"))
        pulls = [pr(1, "batch-1/P001-a", body="**Territory:** new\n"),
                 pr(2, "batch-1/P002-b", body="**Territory:** angle\n")]
        out = status(routes(pulls=pulls, **size))
        self.assertEqual((out["new_territory_owed"], out["next_territory"]), (1, "any"))
        pulls.append(pr(3, "batch-1/P003-c", body="**Territory:** correction\n"))
        out = status(routes(pulls=pulls, **size))
        self.assertEqual((out["new_territory_owed"], out["next_territory"]), (1, "new"))  # one place left, one owed

    def test_the_quota_is_met_when_enough_papers_are_new(self):
        pulls = [pr(1, "batch-1/P001-a", body="**Territory:** New (the firmament)\n"),
                 pr(2, "batch-1/P002-b", body="**Territory:** new\n"),
                 pr(3, "batch-1/P003-c")]
        r = routes(pulls=pulls, **{f"repos/{REPO}/contents/PLAN.md?ref=main": "- Batch size: 4\n"})
        out = status(r)
        self.assertEqual((out["new_territory_owed"], out["next_territory"]), (0, "any"))

    def test_a_batch_of_twenty_owes_ten(self):
        r = routes(**{f"repos/{REPO}/contents/PLAN.md?ref=main": "- Batch size: 20\n"})
        self.assertEqual(status(r)["new_territory_owed"], 10)


class Revising(unittest.TestCase):
    def test_owner_comments_of_each_kind(self):
        line = comment(21, "This verse is misread")
        line.update({"path": "papers/P002-x.md", "line": 14})
        review = {"id": 31, "body": "Tighten the end", "user": {"login": OWNER},
                  "submitted_at": "2026-12-05T12:00:00Z", "html_url": "u"}
        empty_review = {"id": 32, "body": "", "user": {"login": OWNER},
                        "submitted_at": "2026-12-05T12:00:00Z", "html_url": "u"}
        pulls = [pr(1, "batch-1/P001-x"), pr(2, "batch-1/P002-x")]
        r = routes(pulls=pulls, **{
            f"repos/{REPO}/issues/1/comments": [comment(11, "Why Hebrews 4?")],
            f"repos/{REPO}/pulls/2/comments": [line],
            f"repos/{REPO}/pulls/2/reviews": [review, empty_review]})
        out = status(r)
        self.assertEqual(out["mode"], "revise")
        got = {u["key"]: (u["pull"], u["branch"]) for u in out["unanswered"]}
        self.assertEqual(got, {"ic-11": (1, "batch-1/P001-x"), "rc-21": (2, "batch-1/P002-x"),
                               "rv-31": (2, "batch-1/P002-x")})
        item = [u for u in out["unanswered"] if u["key"] == "rc-21"][0]
        self.assertEqual((item["path"], item["line"]), ("papers/P002-x.md", 14))

    def test_answered_comments_are_done(self):
        r = routes(pulls=[pr(1, "batch-1/P001-x")], **{f"repos/{REPO}/issues/1/comments": [
            comment(11, "Why Hebrews 4?"), comment(12, "Because...\n<!-- answered: ic-11 -->", by_app=True)]})
        self.assertEqual(status(r)["mode"], "write")

    def test_agent_and_strangers_are_not_the_owner(self):
        r = routes(pulls=[pr(1, "batch-1/P001-x")], **{f"repos/{REPO}/issues/1/comments": [
            comment(11, "an agent's note", by_app=True), comment(12, "a stranger", login="someone")]})
        self.assertEqual(status(r)["mode"], "write")

    def test_agent_thread_replies_are_not_his(self):
        reply = comment(22, "Done.\n\n---\n_Generated by [Claude Code](https://claude.ai/code)_")
        reply.update({"path": "papers/P001-x.md", "line": 3})
        r = routes(pulls=[pr(1, "batch-1/P001-x")], **{f"repos/{REPO}/pulls/1/comments": [reply]})
        self.assertEqual(status(r)["mode"], "write")

    def test_no_revise_writes_past_his_comments(self):
        r = routes(pulls=[pr(1, "batch-1/P001-x")],
                   **{f"repos/{REPO}/issues/1/comments": [comment(11, "Why Hebrews 4?")]})
        out = status(r, revise=False)
        self.assertEqual(out["mode"], "write")
        self.assertEqual([u["key"] for u in out["unanswered"]], ["ic-11"])

    def test_revise_comes_before_wait(self):
        pulls = [pr(n, f"batch-1/P00{n}-x") for n in range(1, 6)]
        r = routes(pulls=pulls, **{f"repos/{REPO}/issues/3/comments": [comment(11, "Cut section 2")]})
        self.assertEqual(status(r)["mode"], "revise")


class Focus(unittest.TestCase):
    def test_no_focus_leaves_the_batch_rules(self):
        out = status(routes())
        self.assertIsNone(out["focus"])
        self.assertIsNone(out["next_direction"])

    def test_one_focus_takes_every_paper(self):
        # #9 was served this batch and the last place is the agent's own, yet the focus still takes it.
        pulls = [pr(n, f"batch-1/P00{n}-x", body="**Direction:** #9\n**Territory:** angle") for n in range(1, 5)]
        nine = direction(9, "2026-12-04T00:00:00Z", title="The Logos")
        out = status(routes(pulls=pulls, directions=[nine], focus=[nine],
                            **{f"repos/{REPO}/contents/PLAN.md?ref=main": "- Batch size: 5\n"}))
        self.assertEqual(out["mode"], "write")
        self.assertEqual(out["focus"], 9)
        self.assertEqual(out["next_direction"]["number"], 9)
        self.assertEqual(out["next_territory"], "any")  # the owed uncovered subjects give way

    def test_focus_need_not_also_be_a_direction(self):
        out = status(routes(focus=[direction(12, "2026-12-08T00:00:00Z")]))
        self.assertEqual(out["next_direction"]["number"], 12)

    def test_two_focuses_do_nothing(self):
        r = routes(focus=[direction(12, "2026-12-08T00:00:00Z"), direction(9, "2026-12-04T00:00:00Z")],
                   pulls=[pr(1, "batch-1/P001-x")],
                   **{f"repos/{REPO}/issues/1/comments": [comment(11, "Cut section 2")]})
        out = status(r)
        self.assertEqual(out["mode"], "conflict")  # before revise, so nothing at all is done
        self.assertIn("#9, #12", out["note"])

    def test_pull_requests_are_not_focuses(self):
        stray = {**direction(5, "2026-12-01T00:00:00Z"), "pull_request": {}}
        out = status(routes(focus=[direction(9, "2026-12-04T00:00:00Z"), stray]))
        self.assertEqual(out["focus"], 9)

    def test_conflict_is_printed_with_its_instruction(self):
        original, L.gh = L.gh, Fake(routes(focus=[direction(1, "2026-12-01T00:00:00Z"),
                                                  direction(2, "2026-12-02T00:00:00Z")]))
        try:
            buf = StringIO()
            with redirect_stdout(buf):
                L.main(["status", "--repo", REPO])
            self.assertIn('"mode": "conflict"', buf.getvalue())
            self.assertIn("Do nothing", buf.getvalue())
        finally:
            L.gh = original


class Finishing(unittest.TestCase):
    def test_branch_without_pull_request(self):
        r = routes(pulls=[pr(1, "batch-1/P001-x")], branches=["batch-1/P001-x", "batch-1/P002-y", "notes"])
        out = status(r)
        self.assertEqual(out["mode"], "finish")
        self.assertEqual(out["orphan_branches"], ["batch-1/P002-y"])
        self.assertEqual(out["next_id"], "P003")

    def test_revise_comes_before_finish(self):
        r = routes(pulls=[pr(1, "batch-1/P001-x")], branches=["batch-1/P002-y"],
                   **{f"repos/{REPO}/issues/1/comments": [comment(11, "A question")]})
        self.assertEqual(status(r)["mode"], "revise")


GOOD = """---
id: P007
title: A Title
batch: 2
slot: agent
question: What is asked?
thesis: What is answered.
---

# A Title

## The first part

A claim with a note.[^1] {filler}

## Notes

Scripture quotations are from the King James Version.

[^1]: Augustine, *On the Trinity* 6.5.7.
"""

NOTES = "# P007 research notes\n\n## Claims\n\n- one\n\n## Witnesses\n\n| Claim | Witnesses |\n\n## Sources\n\n- one\n"
PLAN = "## Settings\n- Batch size: 5\n- Length: 1,000–2,500 words\n"


class CheckPaper(unittest.TestCase):
    def make(self, text, notes=NOTES, name="P007-a-title.md"):
        root = Path(tempfile.mkdtemp())
        (root / "papers").mkdir()
        (root / "notes").mkdir()
        paper = root / "papers" / name
        paper.write_text(text, encoding="utf-8")
        if notes is not None:
            (root / "notes" / "P007.md").write_text(notes, encoding="utf-8")
        return paper

    def good(self, words=1200):
        return GOOD.replace("{filler}", " ".join(["word"] * words))

    def test_good_paper_passes(self):
        faults, words = L.check_paper(self.make(self.good()), PLAN)
        self.assertEqual(faults, [])
        self.assertGreater(words, 1000)

    def test_missing_front_matter(self):
        faults, _ = L.check_paper(self.make("# Title\n"), PLAN)
        self.assertIn("front matter", faults[0])

    def test_missing_field_and_bad_id(self):
        text = self.good().replace("thesis: What is answered.\n", "").replace("id: P007", "id: 7")
        faults, _ = L.check_paper(self.make(text), PLAN)
        self.assertTrue(any("`thesis`" in f for f in faults))
        self.assertTrue(any("not of the form" in f for f in faults))

    def test_file_name_must_match_id(self):
        faults, _ = L.check_paper(self.make(self.good(), name="P008-a-title.md"), PLAN)
        self.assertTrue(any("must start with `P007-`" in f for f in faults))

    def test_notes_section_required(self):
        faults, _ = L.check_paper(self.make(self.good().replace("## Notes", "## Sources")), PLAN)
        self.assertTrue(any("`## Notes`" in f for f in faults))

    def test_undefined_and_unused_footnotes(self):
        text = self.good().replace("note.[^1]", "note.[^2]")
        faults, _ = L.check_paper(self.make(text), PLAN)
        self.assertTrue(any("[^2] is cited but never defined" in f for f in faults))
        self.assertTrue(any("[^1] is defined but never cited" in f for f in faults))

    def test_note_marker_before_a_colon_counts_as_cited(self):
        text = self.good().replace("A claim with a note.[^1]", "As Wenham shows[^1]: a claim")
        faults, _ = L.check_paper(self.make(text), PLAN)
        self.assertEqual(faults, [])

    def test_placeholders(self):
        text = self.good().replace("A claim", "TODO A claim [citation needed]")
        faults, _ = L.check_paper(self.make(text), PLAN)
        self.assertEqual(sum("Placeholder" in f for f in faults), 2)

    def test_length_against_plan(self):
        faults, _ = L.check_paper(self.make(self.good(words=200)), PLAN)
        self.assertTrue(any("PLAN.md sets 1000–2500" in f for f in faults))
        faults, _ = L.check_paper(self.make(self.good(words=200)), "")
        self.assertEqual(faults, [])

    def test_territory_must_be_a_known_kind(self):
        text = self.good().replace("thesis: What is answered.\n", "thesis: What is answered.\nterritory: new\n")
        self.assertEqual(L.check_paper(self.make(text), PLAN)[0], [])
        faults, _ = L.check_paper(self.make(text.replace("territory: new", "territory: fresh")), PLAN)
        self.assertTrue(any("territory `fresh`" in f for f in faults))

    def test_notes_file_required_with_its_sections(self):
        faults, _ = L.check_paper(self.make(self.good(), notes=None), PLAN)
        self.assertTrue(any("No research notes" in f for f in faults))
        faults, _ = L.check_paper(self.make(self.good(), notes="# notes\n## Witnesses\n## Sources\n"), PLAN)
        self.assertTrue(any("`## Claims`" in f for f in faults))


class References(unittest.TestCase):
    def test_lists_starting_notes_and_approved_sources_only(self):
        root = Path(tempfile.mkdtemp())
        for d in ("framework/starting", "papers", "notes"):
            (root / d).mkdir(parents=True)
        (root / "framework/starting/essay.md").write_text(
            "# Essay\n\nText.[^1]\n\n## Notes\n\n[^1]: Augustine, *On the Trinity* 6.5.7.\n", encoding="utf-8")
        (root / "framework/starting/inline.md").write_text("# Inline\n\nAs Calvin says (*Institutes* 1.7).\n",
                                                           encoding="utf-8")
        (root / "papers/P001-a.md").write_text("paper", encoding="utf-8")
        (root / "notes/P001.md").write_text("# n\n\n## Claims\n\n- c\n\n## Sources\n\n- Jordan, *Through New Eyes*.\n\n"
                                            "## Objections\n\n- none\n", encoding="utf-8")
        (root / "notes/P002.md").write_text("# n\n\n## Sources\n\n- Not approved yet.\n", encoding="utf-8")
        out = L.references(root)
        self.assertIn("- Augustine, *On the Trinity* 6.5.7.", out)
        self.assertIn("inline.md (cites its sources in the text)", out)
        self.assertIn("- Jordan, *Through New Eyes*.", out)
        self.assertNotIn("Not approved yet", out)
        self.assertNotIn("none", out)


class Covered(unittest.TestCase):
    def test_lists_starting_headings_and_approved_questions(self):
        root = Path(tempfile.mkdtemp())
        for d in ("framework/starting", "papers"):
            (root / d).mkdir(parents=True)
        (root / "framework/starting/essay.md").write_text(
            "# Essay\n\n## The Firmament\n\nText.\n\n## Notes\n\n[^1]: x\n", encoding="utf-8")
        (root / "papers/P001-a.md").write_text(GOOD.replace("{filler}", "x"), encoding="utf-8")
        out = L.covered(root)
        self.assertIn("- Essay", out)
        self.assertIn("- The Firmament", out)
        self.assertNotIn("- Notes", out)
        self.assertIn("- What is asked?", out)


class PlanSettings(unittest.TestCase):
    def test_defaults_and_parsing(self):
        self.assertEqual(L.plan_settings(""), {"batch_size": 5, "length": None})
        self.assertEqual(L.plan_settings("- Batch size: 4\n- Length: 1,000 to 2,500 words"),
                         {"batch_size": 4, "length": [1000, 2500]})


if __name__ == "__main__":
    unittest.main()
