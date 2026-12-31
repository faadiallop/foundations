import io
import itertools
import json
import shlex
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import next_work as N  # noqa: E402

OWNER, ORDER = "owner", "app,site,book"
NOW = datetime(2026, 12, 29, 15, 0)


class GitHub:
    """What GitHub's search holds, answered as `gh api` answers it."""

    def __init__(self):
        self.issues, self.asked, self.days = [], [], itertools.count(1)
        self.got, self.releases, self.shas = [], {}, itertools.count(1)

    def get(self, path):
        """What `gh api` answers to the reads that are no search. By default no repo has the workflow asked for."""
        self.got.append(path)
        route, _, query = path.partition("?")
        _, owner, name, *rest = route.split("/", 3)
        held, rest = self.releases.get(name.lower()), "".join(rest)
        asked = dict(pair.split("=") for pair in query.split("&") if pair)
        size, page = int(asked.get("per_page", 30)), int(asked.get("page", 1))
        part = slice((page - 1) * size, page * size)
        if held is not None:
            if not rest:
                return {"full_name": "%s/%s" % (owner, name), "default_branch": held["base"]}
            if rest == "actions/workflows/release.yml/runs":
                return {"total_count": len(held["runs"]), "workflow_runs": held["runs"][part]}
            if rest == "compare/%s...next" % held["base"]:
                return {"total_commits": len(held["ahead"]), "commits": [{"sha": s} for s in held["ahead"][part]]}
            if rest == "pulls" and (asked["state"], asked["base"]) == ("closed", "next"):
                return held["pulls"][part]
        raise subprocess.CalledProcessError(1, "gh", stderr="gh: Not Found (HTTP 404)")

    def releasable(self, repo="app"):
        """Give the repo a release workflow and a branch `next`."""
        return self.releases.setdefault(repo, {"base": "main", "runs": [], "ahead": [], "pulls": []})

    def merged(self, number, ago=timedelta(days=1), body="", repo="app", waits=True, at=None):
        """A pull request merged into `next`, which waits unless the default branch has its merge commit."""
        held, sha = self.releasable(repo), "sha%d" % next(self.shas)
        held["pulls"].append({"number": number, "body": body, "merge_commit_sha": sha,
                              "merged_at": (at or NOW - ago).strftime("%Y-%m-%dT%H:%M:%SZ")})
        if waits:
            held["ahead"].append(sha)

    def add(self, number, title="x", body="", labels=(), repo="app", state="open", reason=None, pull=False, draft=False,
            who=OWNER, closed=None, touched="2026-12-29T11:00:00Z", opened=None, comments=0):
        self.issues.append({
            "number": number, "title": title, "body": body, "state": state, "state_reason": reason, "draft": draft,
            "labels": [{"name": n} for n in labels], "pull": pull,
            "user": {"login": who, "type": "Bot" if who.endswith("[bot]") else "User"},
            "created_at": opened or (datetime(2026, 1, 1) + timedelta(days=next(self.days))).strftime("%Y-%m-%dT00:00:00Z"),
            "comments": comments,
            "closed_at": closed or (state == "closed" and "2026-06-01T00:00:00Z") or None, "updated_at": touched,
            "repository_url": "https://api.github.com/repos/%s/%s" % (OWNER, repo)})

    def idea(self, number, said="", **more):
        self.add(number, "Idea %d" % number, "His words.\n\n" + said, ["mason-idea"], **more)

    def blueprint(self, number, body="", labels=(), **more):
        self.add(number, "Blueprint %d" % number, body, ["mason-blueprint", *labels], **more)

    def ticket(self, number, blueprint, labels=(), blockers="none", **more):
        name = "#%d" % blueprint if isinstance(blueprint, int) else blueprint
        self.add(number, "T%d" % number, "Blueprint: %s\n\n## What to build\nAs #100 did.\n\n## Blocked by\n\n- %s\n" % (
            name, blockers), ["mason-ticket", *labels], **more)

    def __call__(self, query, page):
        """As GitHub does, it lists the first thousand that a search finds and refuses to go past them."""
        self.asked.append(query)
        if page * N.PAGE > 1000:
            raise OSError("HTTP 422: Only the first 1000 search results are available")
        words = shlex.split(query)
        after = {w.split(":", 1)[0]: w.split(":", 1)[1] for w in words if ":" in w}
        phrase = next((w for w in words if w.startswith("Blueprint: ")), "")
        found = [i for i in self.issues
                 if ("is:pr" in words) == i["pull"]
                 and ("is:open" not in words or i["state"] == "open")
                 and ("is:closed" not in words or i["state"] == "closed")
                 and ("reason:completed" not in words or i["state_reason"] == "completed")
                 and ("draft:false" not in words or not i["draft"])
                 and i["created_at"][:10] >= after.get("created", ">=")[2:]
                 and (i["closed_at"] or "")[:10] >= after.get("closed", ">=")[2:]
                 and after.get("repo", N.repo_of(i)).lower() == N.repo_of(i).lower()
                 and phrase.lower() in i["body"].lower()
                 and all(w[6:] in {l["name"] for l in i["labels"]} for w in words if w.startswith("label:"))
                 and all(w[7:] == i["user"]["login"] for w in words if w.startswith("author:"))]
        return {"total_count": len(found), "items": found[(page - 1) * N.PAGE:page * N.PAGE]}


class NextWork(unittest.TestCase):

    goals = ORDER

    def setUp(self):
        self.github = GitHub()

    def said(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(N.main(["--owner", OWNER, "--order", self.goals], self.github, self.github.get, NOW), 0)
        return out.getvalue()

    def next(self):
        return self.said().split("\nNext:\n")[1]

    def test_n5_an_idea_with_no_verdict_is_to_be_sorted(self):
        self.github.idea(1)
        self.assertIn("Sort: owner/app#1 Idea 1", self.next())

    def test_n5_an_idea_that_another_account_filed_is_left_out(self):
        self.github.idea(1, who="stranger")
        self.assertNotIn("#1", self.said())

    def test_n5_a_taken_idea_is_to_be_planned(self):
        self.github.idea(1, "Mason: taken. Small.")
        self.assertIn("Plan: owner/app#1 Idea 1", self.next())

    def test_n5_one_put_off_is_listed_with_what_it_waits_for_and_is_not_planned(self):
        self.github.idea(1, "Mason: later. Until #9 is released.")
        self.assertIn("Until #9 is released", self.said())
        self.assertNotIn("Plan:", self.next())

    def order(self, *ideas):
        for number, (repo, words) in enumerate(ideas, 1):
            self.github.idea(number, "Mason: taken. " + words, repo=repo)
        lines = [l for l in self.said().split("\n\nPut off:")[0].splitlines() if l.startswith("- ")]
        return [int(l.split("#")[1].split()[0]) for l in lines]

    def test_n6_ideas_go_by_goal_then_faults_then_the_core_then_what_frees_others_then_size_then_age(self):
        self.assertEqual(self.order(("book", "Small."), ("app", "Large."), ("site", "Small."), ("app", "Fault, large."),
                                    ("app", "Small."), ("app", "Frees #3, large."), ("app", "Small."), ("app", "Core, large.")),
                         [4, 8, 6, 5, 7, 2, 3, 1])

    def test_n6_what_stands_after_a_colon_tells_what_is_taken_and_moves_nothing(self):
        self.assertEqual(self.order(("app", "Large: the small first part, which mends a fault."), ("app", "Medium.")), [2, 1])
        self.github = GitHub()
        self.assertEqual(self.order(("app", "Small: pages for book lovers."), ("site", "Small.")), [1, 2])

    def test_n6_the_goals_in_another_order_put_the_same_ideas_in_another_order(self):
        ideas = (("app", "Small."), ("site", "Small."), ("book", "Small."))
        self.assertEqual(self.order(*ideas), [1, 2, 3])
        self.github, self.goals = GitHub(), "Book, app, site"
        self.assertEqual(self.order(*ideas), [3, 1, 2])

    def test_n6_an_idea_that_serves_another_goal_than_its_repos_says_so_and_goes_by_that(self):
        self.assertEqual(self.order(("app", "For book, small."), ("site", "Small.")), [2, 1])

    def test_n6_what_he_puts_first_goes_first_whatever_its_goal(self):
        self.assertEqual(self.order(("app", "Fault, small."), ("book", "First. Large.")), [2, 1])

    def test_n6_an_idea_taken_for_its_first_part_is_not_one_he_put_first(self):
        self.assertEqual(self.order(("app", "Small."), ("book", "Its first part, small."), ("book", "First part only, small.")),
                         [1, 2, 3])

    def test_n6_one_whose_repo_is_in_no_goal_goes_last_and_the_repo_is_named(self):
        self.assertEqual(self.order(("elsewhere", "Fault, small."), ("book", "Large.")), [2, 1])
        self.assertIn("owner/elsewhere is not in the order given", self.said())
        self.assertNotIn("owner/book is not in", self.said())

    def test_n6_the_last_verdict_an_idea_carries_is_the_one_that_counts(self):
        self.github.idea(1, "Mason: later. Until #9 is released.\n\nMason: taken. Small.\r\n")
        self.assertIn("Plan: owner/app#1", self.next())

    def test_n29_the_footer_that_a_cloud_session_leaves_below_it_hides_no_verdict(self):
        self.github.idea(1, "Mason: taken. Small.\n\n---\n_Generated by [Claude Code](https://claude.ai/code)_")
        self.assertIn("Plan: owner/app#1", self.next())

    def test_n25_a_line_like_a_verdict_with_words_below_it_is_none(self):
        self.github.idea(1, "Say this where an idea is refused:\nMason: later. Until he says so.\nThen stop.")
        self.assertIn("Sort: owner/app#1 Idea 1", self.next())

    def test_n6_the_order_of_his_goals_has_to_be_given(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(N.main(["--owner", OWNER], self.github), 2)

    def test_n7_one_idea_is_planned_at_a_time(self):
        self.order(("app", "Small."), ("site", "Small."))
        self.assertEqual(self.next().count("Plan:"), 1)

    def under_way(self, count, **more):
        for n in range(100, 100 + 10 * count, 10):
            self.github.blueprint(n, labels=["mason-ready"], **more)
            self.github.ticket(n + 1, n, **more)

    def test_n7_none_is_planned_for_a_repo_that_has_a_build_under_way_and_one_that_waits(self):
        self.github.idea(1, "Mason: taken. Small.")
        self.under_way(1)
        self.assertIn("Plan: owner/app#1", self.next())
        self.github = GitHub()
        self.github.idea(1, "Mason: taken. Small.")
        self.under_way(2)
        self.assertNotIn("Plan:", self.next())

    def test_n7_the_next_idea_in_another_repo_is_planned_then(self):
        self.github.idea(1, "Mason: taken. Small.")
        self.github.idea(2, "Mason: taken. Small.", repo="site")
        self.under_way(2)
        self.assertIn("Plan: owner/site#2", self.next())

    def test_n7_a_blueprint_whose_tickets_are_all_closed_is_not_under_way(self):
        self.github.idea(1, "Mason: taken. Small.")
        for n in (100, 110, 120):
            self.github.blueprint(n, labels=["mason-ready"])
            self.github.ticket(n + 1, n, state="closed")
        self.assertIn("Plan: owner/app#1", self.next())

    def test_n7_a_ticket_of_the_same_number_in_another_repo_does_not_count(self):
        self.github.idea(1, "Mason: taken. Small.")
        for n in (100, 110):
            self.github.blueprint(n, labels=["mason-ready"])
            self.github.ticket(n + 1, n, repo="site")
        self.assertIn("Plan: owner/app#1", self.next())

    def test_n8_none_is_planned_for_a_repo_where_much_waits_for_his_merge(self):
        self.github.idea(1, "Mason: taken. Small.", repo="book")
        for n in range(N.HIS_LIST):
            self.github.add(50 + n, pull=True, repo="book")
        self.github.add(90, pull=True, repo="book", draft=True)
        self.assertNotIn("Plan:", self.next())
        self.assertIn("owner/book: %d" % N.HIS_LIST, self.said())
        self.github.issues.pop(1)
        self.assertIn("Plan: owner/book#1", self.next())

    def test_n8_a_strangers_pull_requests_hold_nothing_up_and_a_bots_count(self):
        for who, planned in (("stranger", True), ("claude[bot]", False)):
            with self.subTest(who=who):
                self.github = GitHub()
                self.github.idea(1, "Mason: taken. Small.")
                for n in range(N.HIS_LIST):
                    self.github.add(50 + n, pull=True, who=who)
                self.assertEqual("Plan:" in self.next(), planned)

    def test_n22_an_idea_that_is_passed_over_for_now_says_why(self):
        self.github.idea(1, "Mason: taken. Small.")
        self.github.idea(2, "Mason: taken. Small.", repo="site")
        self.under_way(2)
        for n in range(N.HIS_LIST):
            self.github.add(50 + n, pull=True, repo="site")
        said = self.said()
        self.assertIn("- owner/app#1 Idea 1 (Small.), not planned now: 2 builds there wait their turn", said)
        self.assertIn("- owner/site#2 Idea 2 (Small.), not planned now: 5 pull requests there wait for his merge", said)

    def test_n23_an_idea_that_another_session_is_planning_is_passed_over_for_three_hours(self):
        self.github.idea(2, "Mason: taken. Large.")
        for since, planned in (("2026-12-29T12:10Z", 2), ("2026-12-29T11:50Z", 1)):
            with self.subTest(since=since):
                self.github.issues = self.github.issues[:1]
                self.github.idea(1, "Mason: taken. Small. Planning since %s." % since)
                self.assertIn("Plan: owner/app#%d" % planned, self.next())
        self.assertNotIn("not planned now: ", self.said())

    def test_n23_one_whose_planning_was_begun_twice_and_never_filed_is_to_be_put_off(self):
        self.github.idea(1, "Mason: taken. Small: a part. Planning since 2026-12-28T10:00Z. Planning since 2026-12-28T20:00Z.")
        self.assertNotIn("Plan:", self.next())
        self.assertIn("not planned now: its planning was begun 2 times and never filed", self.said())
        self.assertIn("Sort: owner/app#1 Idea 1 (its planning was begun 2 times and never filed: put it off, and say why)",
                      self.next())

    def errand(self, number, said="Mason: taken. Small.", **more):
        self.github.add(number, "Errand: %d" % number, "His words.\n\n" + said, ["mason-idea"], **more)

    def errands(self):
        return [l for l in self.next().splitlines() if l.startswith("Errand:")]

    def test_c15_the_first_taken_errand_stands_on_its_own_line_ahead_of_the_plan(self):
        self.github.idea(1, "Mason: taken. Small.")
        self.errand(2, "Mason: taken. Large.")
        self.errand(3)
        self.assertEqual(self.next(), "Errand: owner/app#3 Errand: 3\nPlan: owner/app#1 Idea 1\n")

    def test_c15_it_stands_ahead_of_a_finish_line_and_never_shows_as_a_plan(self):
        self.errand(1)
        self.assertEqual(self.next(), "Errand: owner/app#1 Errand: 1\n")
        self.github.blueprint(100)
        self.assertEqual(self.next(), "Errand: owner/app#1 Errand: 1\n"
                                      "Finish: owner/app#100 Blueprint 100 (a blueprint that no build was given)\n")

    def test_c16_nothing_that_waits_in_its_repo_holds_an_errand_up(self):
        holds = {
            "five pull requests": lambda: [self.github.add(50 + n, pull=True) for n in range(N.HIS_LIST)],
            "two builds": lambda: self.under_way(2),
            "a release under way": self.running,
            "a release stopped": lambda: self.failed(comments=1, touched="2026-12-29T14:00:00Z"),
            "a release to mend": self.failed}
        for name, hold in holds.items():
            with self.subTest(name=name):
                self.github = GitHub()
                self.github.idea(1, "Mason: taken. Small.")
                self.errand(2)
                hold()
                self.assertEqual(self.errands(), ["Errand: owner/app#2 Errand: 2"])
                self.assertNotIn("Plan:", self.next())
                self.assertIn("- owner/app#1 Idea 1 (Small.), not planned now: ", self.said())
                self.assertIn("- owner/app#2 Errand: 2 (Small.)\n", self.said())

    def test_c17_an_errand_claimed_in_the_last_three_hours_is_passed_over(self):
        self.errand(2, "Mason: taken. Large.")
        for since, taken_up in (("2026-12-29T12:10Z", 2), ("2026-12-29T11:50Z", 1)):
            with self.subTest(since=since):
                self.github.issues = self.github.issues[:1]
                self.errand(1, "Mason: taken. Small. Planning since %s." % since)
                self.assertEqual(self.errands(), ["Errand: owner/app#%d Errand: %d" % (taken_up, taken_up)])

    def test_c17_one_claimed_twice_is_to_be_put_off_and_one_put_off_is_listed_with_what_it_waits_for(self):
        self.errand(1, "Mason: taken. Small. Planning since 2026-12-28T10:00Z. Planning since 2026-12-28T20:00Z.")
        self.errand(2, "Mason: later. Until January 5, 2027.")
        self.errand(3, "Mason: taken. Large.")
        self.assertEqual(self.errands(), ["Errand: owner/app#3 Errand: 3"])
        self.assertIn("Sort: owner/app#1 Errand: 1 (its planning was begun 2 times and never filed: put it off, and say why)",
                      self.next())
        self.assertIn("Put off:\n- owner/app#2 Errand: 2 (Until January 5, 2027.)\n", self.said())

    def test_n8_the_repo_whose_changes_merge_without_him_is_neither_counted_nor_held_up(self):
        self.github.idea(1, "Mason: taken. Small.", repo="Apologetics-Bootcamp")
        for n in range(N.HIS_LIST):
            self.github.add(50 + n, pull=True, repo="Apologetics-Bootcamp")
        self.assertIn("Plan: owner/Apologetics-Bootcamp#1", self.next())
        self.assertNotIn("Apologetics-Bootcamp: ", self.said())

    def test_n19_what_was_built_in_the_last_day_is_listed(self):
        self.github.blueprint(100, state="closed", reason="completed", closed="2026-12-28T16:00:00Z")
        self.github.blueprint(110, state="closed", reason="completed", closed="2026-12-28T14:00:00Z")
        self.github.blueprint(120, state="closed", reason="not_planned", closed="2026-12-29T01:00:00Z")
        self.assertIn("Built in the last day:\n- owner/app#100 Blueprint 100\n\n", self.said())

    def test_n9_an_idea_that_a_blueprint_names_is_not_planned_again(self):
        for n, ref in enumerate(("Idea: #1", "Idea: owner/app#2"), 1):
            self.github.idea(n, "Mason: taken. Small.")
            self.github.blueprint(100 * n, ref + "\n\n## What and why", ["mason-ready"])
            self.github.ticket(100 * n + 1, 100 * n)
        self.assertNotIn("Plan:", self.next())

    def test_n9_the_line_that_names_it_is_read_however_it_is_dressed(self):
        for line in ("Idea: Owner/App#1", "**Idea:** #1", "Idea: #1.", "- Idea: owner/app#1 (the first part)", "idea: #1"):
            with self.subTest(line=line):
                self.github = GitHub()
                self.github.idea(1, "Mason: taken. Small.")
                self.github.blueprint(100, line, ["mason-ready"])
                self.github.ticket(101, 100)
                self.assertNotIn("Plan:", self.next())

    def test_n9_a_repo_is_the_same_in_whatever_letters_it_is_named(self):
        self.github.idea(1, "Mason: taken. Small.", repo="App")
        self.github.blueprint(100, "Idea: owner/app#1", repo="site")
        self.github.ticket(101, "Owner/Site#100", repo="site", state="closed")
        self.assertEqual(self.next(), "Nothing.\n")

    def test_n9_one_that_a_stranger_wrote_names_nothing(self):
        self.github.idea(1, "Mason: taken. Small.")
        self.github.blueprint(100, "Idea: #1", who="stranger")
        self.github.blueprint(110, "Idea: #1", who="stranger", state="closed", reason="completed")
        self.assertIn("Plan: owner/app#1", self.next())

    def test_n9_an_idea_he_opened_again_after_it_was_built_is_not_closed_again(self):
        self.github.idea(1, "Mason: taken. First.", reason="reopened")
        self.github.blueprint(100, "Idea: #1", state="closed", reason="completed")
        self.assertIn("Plan: owner/app#1", self.next())
        self.assertNotIn("Close:", self.next())

    def test_n9_a_blueprint_can_name_more_ideas_than_one(self):
        for n in range(1, 5):
            self.github.idea(n, "Mason: taken. Small.")
        self.github.blueprint(100, "Idea: #1\nIdea: owner/app#2, #3", ["mason-ready"])
        self.github.ticket(101, 100)
        self.assertIn("Plan: owner/app#4", self.next())

    def test_n9_an_open_idea_whose_blueprint_is_built_is_to_be_closed(self):
        self.github.idea(1, "Mason: taken. Small.")
        self.github.blueprint(100, "Idea: #1\n", state="closed", reason="completed")
        self.assertIn("Close: owner/app#1 Idea 1, built by owner/app#100", self.next())

    def test_n9_one_whose_blueprint_was_dropped_can_be_planned_again(self):
        self.github.idea(1, "Mason: taken. Small.")
        self.github.blueprint(100, "Idea: #1\n", state="closed", reason="not_planned")
        self.assertIn("Plan: owner/app#1", self.next())

    def test_n10_the_bench_comes_first_and_what_duet_builds_is_left_out_of_it(self):
        self.github.idea(1)
        self.github.blueprint(100, labels=["mason-ready", "mason-bench"])
        self.github.blueprint(110, labels=["mason-ready"])
        self.github.ticket(111, 110, ["mason-bench"])
        self.github.blueprint(120, labels=["mason-bench"])
        self.github.ticket(121, 120, ["mason-bench"])
        self.assertEqual([l.split()[:2] for l in self.next().splitlines()],
                         [["Bench:", "owner/app#100"], ["Bench:", "owner/app#111"], ["Sort:", "owner/app#1"]])

    def test_n10_a_blueprint_on_the_bench_for_a_new_cost_waits_for_him_and_not_for_the_run(self):
        self.github.blueprint(100, "New cost: $5 a month", ["mason-ready", "mason-bench"])
        self.github.blueprint(110, "New cost: $5 a month, accepted by the owner on Jan 3, 2027", ["mason-ready", "mason-bench"])
        self.assertEqual(self.next(), "Bench: owner/app#110 Blueprint 110\n")
        self.assertIn("Waits for his yes to a new cost:\n- owner/app#100 Blueprint 100 ($5 a month)", self.said())

    def test_n10_one_on_the_bench_takes_no_place_in_the_builders_line(self):
        self.github.idea(1, "Mason: taken. Small.")
        self.under_way(2)
        self.github.issues[1]["labels"].append({"name": "mason-bench"})
        self.assertIn("Plan: owner/app#1", self.next())

    def test_n13_a_blueprint_that_was_written_and_never_cut_into_tickets_is_finished_before_a_new_one_is_planned(self):
        self.github.idea(1, "Mason: taken. Small.")
        self.github.blueprint(100, labels=["mason-bench"], repo="posts")
        self.assertIn("Finish: owner/posts#100 Blueprint 100", self.next())
        self.assertNotIn("Plan:", self.next())

    def test_n13_one_that_waits_for_his_yes_to_a_cost_holds_up_no_planning(self):
        self.github.idea(1, "Mason: taken. Small.")
        self.github.blueprint(100, "New cost: $5 a month\n", labels=["mason-bench"])
        self.assertEqual(self.next(), "Plan: owner/app#1 Idea 1\n")
        self.assertIn("Waits for his yes to a new cost:\n- owner/app#100 Blueprint 100 ($5 a month)", self.said())

    def test_n24_so_does_an_idea_that_was_put_off_for_a_cost(self):
        self.github.idea(1, "Mason: later. Until he says yes to $5 a month for maps: the free ones have no search.")
        self.github.idea(2, "Mason: later. Until #9 is built.")
        said = self.said()
        self.assertIn("Waits for his yes to a new cost:\n"
                      "- owner/app#1 Idea 1 ($5 a month for maps: the free ones have no search.)", said)
        self.assertIn("Put off:\n- owner/app#2 Idea 2 (Until #9 is built.)\n", said)

    def test_n13_a_ticket_of_another_blueprint_whose_number_begins_alike_does_not_count(self):
        self.github.blueprint(10, labels=["mason-bench"])
        self.github.ticket(101, 100)
        self.assertIn("Finish: owner/app#10 ", self.next())

    def test_n13_of_two_such_the_one_that_serves_the_higher_goal_comes_first(self):
        self.github.blueprint(100, repo="book")
        self.github.blueprint(110, repo="site")
        self.assertIn("Finish: owner/site#110", self.next())

    TWO_SLICES = "### T1: one\n\n### T2: two\n"

    def test_n13_one_that_a_session_builds_or_built_has_all_its_tickets_and_is_left_to_it(self):
        for name, bench, first in (("Duet", ["mason-bench"], {}), ("a ticket is done", [], {"state": "closed"}),
                                   ("a ticket is building", [], {"labels": ["mason-building"]}),
                                   ("a ticket is on the bench", [], {"labels": ["mason-bench"]})):
            with self.subTest(name=name):
                self.github = GitHub()
                self.github.blueprint(100, self.TWO_SLICES, bench)
                self.github.ticket(101, 100, **first)
                self.github.ticket(102, 100)
                self.assertNotIn("Finish:", self.next())

    def test_n26_a_filing_that_stopped_before_its_last_ticket_or_before_the_mark_is_to_be_finished(self):
        for name, bench, tickets in (("a ticket is lacking", [], 1), ("so it is with the bench label on", ["mason-bench"], 1),
                                     ("only the mark is lacking", [], 2)):
            with self.subTest(name=name):
                self.github = GitHub()
                self.github.blueprint(100, self.TWO_SLICES, bench)
                for n in range(tickets):
                    self.github.ticket(101 + n, 100)
                self.assertIn("Finish: owner/app#100 Blueprint 100", self.next())

    def test_n27_what_was_touched_in_the_last_three_hours_is_left_to_the_session_that_has_it_in_hand(self):
        for touched, listed in (("2026-12-29T12:10:00Z", False), ("2026-12-29T11:50:00Z", True)):
            with self.subTest(touched=touched):
                self.github = GitHub()
                self.github.blueprint(100, touched=touched)
                self.assertEqual("Finish:" in self.next(), listed)

    def test_n13_none_is_finished_for_a_repo_where_two_builds_wait_their_turn(self):
        self.under_way(2)
        self.github.blueprint(200)
        self.assertNotIn("Finish:", self.next())

    def test_n12_work_that_only_waits_on_an_open_ticket_starts_nothing(self):
        self.github.blueprint(100, labels=["mason-ready"])
        self.github.ticket(101, 100, ["mason-bench"])
        self.github.ticket(102, 100, blockers="#101")
        self.assertNotIn("Start:", self.next())
        self.github.issues[1]["state"] = "closed"
        self.assertIn("Start:", self.next())

    def test_n28_work_that_waits_on_an_open_issue_of_another_repo_starts_nothing_though_that_is_no_ticket(self):
        self.github.blueprint(100, labels=["mason-ready"])
        self.github.ticket(101, 100, blockers="Owner/Site#5")
        self.github.add(5, repo="site")
        self.assertNotIn("Start:", self.next())
        self.github.issues[-1]["state"] = "closed"
        self.assertIn("Start:", self.next())

    def test_c1_work_that_waits_on_an_open_issue_of_its_own_repo_starts_nothing_though_that_is_no_ticket(self):
        for blockers in ("#5", "Owner/App#5"):
            for labels in (["mason-blueprint"], []):
                with self.subTest(blockers=blockers, labels=labels):
                    self.github = GitHub()
                    self.github.add(5, labels=labels)
                    self.github.blueprint(100, labels=["mason-ready"])
                    self.github.ticket(101, 100, blockers=blockers)
                    self.assertNotIn("Start:", self.next())
                    self.github.issues[0]["state"] = "closed"
                    self.assertIn("Start: the Mason workflow in owner/app, where owner/app#100 waits", self.next())

    def test_c1_a_blocker_that_is_an_open_ticket_has_no_repo_read_whole_for_it(self):
        self.github.blueprint(100, labels=["mason-ready"])
        self.github.ticket(101, 100, ["mason-bench"])
        self.github.ticket(102, 100, blockers="#101")
        self.assertNotIn("Start:", self.next())
        self.assertNotIn("repo:owner/app is:issue is:open", self.github.asked)

    def test_n28_a_strangers_repo_is_not_read_whole_for_it(self):
        self.github.blueprint(100, labels=["mason-ready"])
        self.github.ticket(101, 100, blockers="stranger/big#5")
        self.assertIn("Start:", self.next())
        self.assertNotIn("repo:stranger/big is:issue is:open", self.github.asked)

    def test_n12_the_repo_that_holds_the_ticket_is_the_one_to_start(self):
        self.github.blueprint(100, labels=["mason-ready"])
        self.github.ticket(101, "owner/app#100", repo="site")
        self.assertIn("Start: the Mason workflow in owner/site, where owner/app#100 waits", self.next())
        self.assertNotIn("workflow in owner/app,", self.next())

    def test_n12_a_repo_where_work_waits_and_nothing_is_building_is_to_be_started(self):
        self.under_way(2)
        self.assertEqual(self.next().count("Start:"), 1)
        self.assertIn("Start: the Mason workflow in owner/app, where owner/app#100 waits", self.next())
        self.github.issues[1]["labels"].append({"name": "mason-building"})
        self.assertNotIn("Start:", self.next())

    def test_n11_with_nothing_to_do_it_says_so(self):
        self.assertIn("Nothing.", self.next())

    def test_n11_more_than_one_page_of_ideas_is_read(self):
        for n in range(1, N.PAGE + 3):
            self.github.idea(n, "Mason: taken. Small.")
        self.assertIn("#%d " % (N.PAGE + 2), self.said())

    def test_n11_more_finished_work_than_github_will_list_does_not_stop_it(self):
        for n in range(1000, 3100, 2):
            self.github.blueprint(n, state="closed", reason="completed")
            self.github.ticket(n + 1, n, state="closed")
        self.github.idea(1, "Mason: taken. Small.")
        self.github.idea(2, "Mason: taken. Large.")
        self.github.blueprint(100, "Idea: #1")
        self.github.ticket(101, 100, state="closed")
        self.github.blueprint(110, "Idea: #2", state="closed", reason="completed")
        self.assertEqual(self.next().splitlines(), ["Close: owner/app#2 Idea 2, built by owner/app#110"])

    def test_n13_one_whose_tickets_lie_in_another_repo_is_not_finished_either(self):
        self.github.blueprint(100)
        self.github.add(101, "T101", "Blueprint: owner/app#100\n", ["mason-ticket"], repo="site", state="closed")
        self.assertNotIn("Finish:", self.next())

    def test_n11_github_out_of_reach_is_said_and_nothing_is_guessed(self):
        def down(query, page):
            raise OSError("no route")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(N.main(["--owner", OWNER, "--order", ORDER], down, self.github.get), 3)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("no route", err.getvalue())

    def test_n11_a_search_that_github_cut_short_is_not_taken_for_the_whole(self):
        def partial(query, page):
            return {"total_count": 1, "incomplete_results": True, "items": []}
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertEqual(N.main(["--owner", OWNER, "--order", ORDER], partial, self.github.get), 3)
        self.assertIn("incomplete", err.getvalue())

    def refused(self, get):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(N.main(["--owner", OWNER, "--order", ORDER], self.github, get, NOW), 3)
        self.assertEqual(out.getvalue(), "")
        return err.getvalue()

    def test_c8_no_such_workflow_is_an_answer_and_another_error_is_github_not_read(self):
        self.github.idea(1, "Mason: taken. Small.")
        self.assertIn("Plan: owner/app#1", self.next())
        self.assertTrue(any("release.yml" in path for path in self.github.got))

        def broken(path):
            raise subprocess.CalledProcessError(1, "gh", stderr="gh: Server Error (HTTP 500)")
        self.assertIn("GitHub could not be read whole (gh: Server Error (HTTP 500))", self.refused(broken))

    def released(self, number, opened, repo="app"):
        self.github.add(number, "Release", labels=["release"], repo=repo, state="closed", opened=opened)

    def releases(self):
        return self.said().split("Releases:\n")[1].split("\n\n")[0].splitlines()

    def test_c1_each_repo_with_a_release_workflow_says_what_waits_and_when_it_last_went_out(self):
        self.released(1, "2026-12-01T10:00:00Z")
        self.released(2, "2026-12-20T10:00:00Z")
        self.github.merged(11, timedelta(days=1.6))
        self.github.merged(12, timedelta(days=1.6))
        self.github.merged(13, waits=False, at=datetime(2026, 12, 20, 10, 0, 1))
        self.github.merged(14)
        self.github.releases["app"]["pulls"][-1]["merged_at"] = None
        self.github.releasable("book")
        said = self.releases()
        self.assertIn("- owner/app: 2 pull requests wait for a release, 3 days between them, last release 2026-12-20", said)
        self.assertIn("- owner/book: 0 pull requests wait for a release, 0 days between them, no release yet", said)
        self.assertIn("- No release workflow: owner/site", said)

    def test_c1_the_repos_with_no_release_workflow_are_named_in_one_line(self):
        self.assertEqual(self.releases(), ["- No release workflow: owner/app, owner/site, owner/book"])

    def test_c1_every_page_of_commits_and_of_pull_requests_is_read(self):
        for n in range(N.PAGE + 20):
            self.github.merged(1000 + n, waits=False)
        self.github.releasable()["ahead"] += ["plain%d" % n for n in range(N.PAGE + 20)]
        self.github.merged(11)
        self.assertIn("- owner/app: 1 pull request waits for a release, 1 day between them, no release yet", self.releases())

    def test_c1_next_is_compared_with_the_repos_own_default_branch(self):
        self.github.releasable()["base"] = "trunk"
        self.github.merged(11)
        self.assertIn("- owner/app: 1 pull request waits for a release, 1 day between them, no release yet", self.releases())

    def test_c8_any_other_read_that_fails_is_github_not_read_even_a_404(self):
        def no_next(path):
            if "/runs" in path:
                return {"total_count": 0, "workflow_runs": []}
            return self.github.get(path)
        self.assertIn("HTTP 404", self.refused(no_next))

    def pile(self, repo="app", over=timedelta(days=1)):
        """Seven merges that have waited 30 days between them, and `over` more."""
        for n in range(6):
            self.github.merged(20 + n, timedelta(days=4), repo=repo)
        self.github.merged(26, timedelta(days=6) + over, repo=repo)

    def test_c2_at_thirty_days_between_them_the_release_is_due(self):
        for over, due in ((timedelta(seconds=-1), False), (timedelta(), True), (timedelta(days=1), True)):
            with self.subTest(over=over):
                self.github = GitHub()
                self.pile(over=over)
                lines = [l for l in self.next().splitlines() if l.startswith("Release:")]
                self.assertEqual(lines, ["Release: owner/app, due: 7 changes have waited %d days between them"
                                         % (30 + over.days)] if due else [])

    def test_c3_a_change_that_asks_to_go_out_now_makes_the_release_due_at_once(self):
        for line in ("Release: now. Sign-in fails.", "- Release: now. Sign-in fails.", "**Release:** now. Sign-in fails.",
                     "**Release: now.** Sign-in fails.", "* **Release: now**. Sign-in fails.\r",
                     "**Release**: now. Sign-in fails.", "- **Release**: now. Sign-in fails.",
                     "__Release__: now. Sign-in fails.", "- __Release__: now. Sign-in fails.",
                     "__Release: now__. Sign-in fails.", "Release: **now**. Sign-in fails."):
            with self.subTest(line=line):
                self.github = GitHub()
                self.github.merged(7, body="What it does.\n\n%s\nMore." % line)
                self.github.merged(8)
                self.assertIn("Release: owner/app, due: owner/app#7 asks to go out now: Sign-in fails.\n", self.next())

    def test_c3_the_same_words_in_the_middle_of_a_sentence_or_in_one_that_waits_no_more_do_not_count(self):
        self.github.merged(7, body="Put the line Release: now. in a pull request that cannot wait.")
        self.github.merged(8, body="Release: now. It is out already.", waits=False)
        self.github.merged(9, body="Put **Release**: now. in one that cannot wait.\n**Release**: nowadays.")
        self.assertNotIn("Release:", self.next())

    def running(self, repo="app", status="in_progress"):
        self.github.releasable(repo)["runs"].insert(0, {"status": status, "run_started_at": "2026-12-29T14:00:00Z"})

    def work_in_app(self):
        """In `app` an idea to plan, a blueprint to finish and work to start, and the same in `site`."""
        for n, repo in ((0, "app"), (500, "site")):
            self.github.idea(n + 1, "Mason: taken. Small.", repo=repo)
            self.github.blueprint(n + 100, labels=["mason-ready"], repo=repo)
            self.github.ticket(n + 101, n + 100, repo=repo)
            self.github.blueprint(n + 200, repo=repo)

    def held(self, reason):
        """Nothing is begun in `app`, for this reason, and the other repo's work goes on as before."""
        said, todo = self.said(), self.next()
        self.assertIn("- owner/app#1 Idea 1 (Small.), not planned now: %s\n" % reason, said)
        for gone in ("Finish: owner/app#", "Plan: owner/app#", "workflow in owner/app,"):
            self.assertNotIn(gone, todo)
        self.assertIn("workflow in owner/site,", todo)
        return todo

    def test_c4_while_a_release_is_under_way_nothing_else_is_begun_in_that_repo(self):
        for status in ("queued", "in_progress", "waiting"):
            with self.subTest(status=status):
                self.github = GitHub()
                self.work_in_app()
                self.running(status=status)
                self.assertIn("Finish: owner/site#700", self.held("a release there is under way"))
                self.assertIn("no release yet, a release under way since 2026-12-29T14:00Z", self.releases()[0])

    def test_c4_only_the_newest_run_tells_it(self):
        self.work_in_app()
        self.running()
        self.running(status="completed")
        self.assertIn("workflow in owner/app,", self.next())
        self.assertNotIn("under way", self.said())

    def test_c4_no_bench_line_leads_to_a_start_in_a_held_repo(self):
        for name, hold in (("under way", self.running),
                           ("stopped", lambda: self.failed(comments=1, touched="2026-12-29T14:00:00Z"))):
            with self.subTest(name=name):
                self.github = GitHub()
                self.github.blueprint(100, labels=["mason-ready", "mason-bench"])
                self.github.blueprint(110, labels=["mason-ready"])
                self.github.ticket(111, 110, ["mason-bench"])
                self.github.blueprint(120, labels=["mason-ready", "mason-bench"], repo="site")
                self.github.ticket(121, "owner/site#120")
                self.github.blueprint(130, labels=["mason-ready", "mason-bench"], repo="site")
                hold()
                self.assertEqual([l for l in self.next().splitlines() if l.startswith("Bench:")],
                                 ["Bench: owner/site#130 Blueprint 130"])

    def failed(self, number=12, labels=(), opened="2026-12-28T10:00:00Z", touched="2026-12-28T10:00:00Z", **more):
        self.github.releasable()
        self.github.add(number, "A release stopped", labels=["release-failed", *labels], opened=opened, touched=touched,
                        **more)

    STOPPED = "Release: owner/app, stopped by owner/app#12, the 2nd time since the last release"

    def stopped_after_one_before(self, **more):
        self.released(1, "2026-12-01T10:00:00Z")
        self.failed(5, opened="2026-11-20T10:00:00Z", state="closed")
        self.failed(6, opened="2026-12-10T10:00:00Z", state="closed")
        self.failed(**more)

    def test_c5_a_stopped_release_holds_its_repo_and_its_mending_takes_the_place_of_planning(self):
        for name, more in (("untouched", {}), ("commented on yesterday", {"comments": 1, "touched": "2026-12-28T15:00:00Z"}),
                           ("touched an hour ago, with no comment", {"touched": "2026-12-29T14:00:00Z"})):
            with self.subTest(name=name):
                self.github = GitHub()
                self.work_in_app()
                self.stopped_after_one_before(**more)
                todo = self.held("a release there is stopped")
                self.assertIn(self.STOPPED + "\n", todo)
                self.assertNotIn("Plan:", todo)
                self.assertNotIn("Finish:", todo)

    def test_c5_one_that_somebody_has_in_hand_is_left_to_him_and_the_other_repos_work_is_planned(self):
        self.work_in_app()
        self.stopped_after_one_before(comments=1, touched="2026-12-29T14:00:00Z")
        todo = self.held("a release there is stopped")
        self.assertNotIn("stopped by", todo)
        self.assertIn("Finish: owner/site#700", todo)

    def test_c5_one_on_the_bench_waits_for_him_and_holds_nothing(self):
        self.work_in_app()
        self.stopped_after_one_before(labels=["mason-bench"])
        todo = self.next()
        self.assertNotIn("stopped by", todo)
        self.assertIn("workflow in owner/app,", todo)
        self.assertIn("Finish: owner/app#200", todo)

    def test_c6_an_open_question_before_a_release_since_the_last_one_is_listed_and_holds_nothing(self):
        for opened, with_him in (("2026-12-28T10:00:00Z", True), ("2026-11-28T10:00:00Z", False)):
            with self.subTest(opened=opened):
                self.github = GitHub()
                self.work_in_app()
                self.released(1, "2026-12-01T10:00:00Z")
                self.github.releasable()
                self.github.add(9, "Before a release: a new privacy notice", labels=["mason-bench"], opened=opened,
                                who="claude[bot]")
                said = self.said()
                part = said.split("Waits for his yes to a release:\n")[1].split("\n\n")[0]
                line = "- owner/app#9 Before a release: a new privacy notice (opened 2026-12-28)"
                self.assertEqual(line in part, with_him)
                self.assertEqual("#9" in said, with_him)
                self.assertNotIn("not planned now", said)
                self.assertIn("workflow in owner/app,", said)

    def test_c7_no_release_is_called_due_while_one_is_under_way_stopped_or_with_him(self):
        states = {
            "under way": lambda: self.running(),
            "stopped": lambda: self.failed(comments=1, touched="2026-12-29T14:00:00Z"),
            "with him": lambda: self.github.add(9, "Before a release", labels=["mason-bench"],
                                                opened="2026-12-28T10:00:00Z"),
            "stopped, and on the bench": lambda: self.failed(labels=["mason-bench"])}
        causes = {"a full pile": self.pile,
                  "a change that asks": lambda: self.github.merged(7, body="Release: now. Sign-in fails.")}
        for (name, state), (cause, make) in itertools.product(states.items(), causes.items()):
            with self.subTest(name=name, cause=cause):
                self.github = GitHub()
                make()
                self.assertIn("Release: owner/app, due:", self.next())
                state()
                self.assertNotIn("Release:", self.next())

    def test_c7_one_that_is_closed_stops_no_release_from_being_due(self):
        self.pile()
        self.failed(state="closed")
        self.assertIn("Release: owner/app, due: 7 changes", self.next())

    def test_c6_a_closed_question_before_a_release_is_no_longer_with_him(self):
        self.pile()
        self.github.add(9, "Before a release", labels=["mason-bench"], opened="2026-12-28T10:00:00Z", state="closed")
        self.assertIn("Release: owner/app, due: 7 changes", self.next())
        self.assertNotIn("#9", self.said())

    def test_c7_release_lines_stand_first_and_a_repo_has_one_at_most(self):
        self.github.idea(1)
        self.github.blueprint(100, labels=["mason-ready", "mason-bench"])
        self.pile()
        self.github.merged(7, body="Release: now. Sign-in fails.")
        self.github.merged(8, body="Release: now. So does sign-out.")
        self.pile("site")
        lines = self.next().splitlines()
        self.assertEqual([l.split(" due: ")[0] for l in lines[:2]], ["Release: owner/app,", "Release: owner/site,"])
        self.assertEqual(sum(l.startswith("Release:") for l in lines), 2)


if __name__ == "__main__":
    unittest.main()
