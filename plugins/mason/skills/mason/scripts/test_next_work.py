import io
import itertools
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import next_work as N  # noqa: E402

OWNER, ORDER = "owner", "app,site,book"


class GitHub:
    """What GitHub's search holds, answered as `gh api` answers it."""

    def __init__(self):
        self.issues, self.asked, self.days = [], [], itertools.count(1)

    def add(self, number, title="x", body="", labels=(), repo="app", state="open", reason=None, pull=False, draft=False,
            who=OWNER):
        self.issues.append({
            "number": number, "title": title, "body": body, "state": state, "state_reason": reason, "draft": draft,
            "labels": [{"name": n} for n in labels], "user": {"login": who}, "pull": pull,
            "created_at": "2026-12-%02dT00:00:00Z" % next(self.days),
            "repository_url": "https://api.github.com/repos/%s/%s" % (OWNER, repo)})

    def idea(self, number, said="", **more):
        self.add(number, "Idea %d" % number, "His words.\n\n" + said, ["mason-idea"], **more)

    def blueprint(self, number, body="", labels=(), **more):
        self.add(number, "Blueprint %d" % number, body, ["mason-blueprint", *labels], **more)

    def ticket(self, number, blueprint, labels=(), **more):
        self.add(number, "T%d" % number, "Blueprint: #%d\n" % blueprint, ["mason-ticket", *labels], **more)

    def __call__(self, query, page):
        self.asked.append(query)
        words = query.split()
        found = [i for i in self.issues
                 if ("is:pr" in words) == i["pull"]
                 and ("is:open" not in words or i["state"] == "open")
                 and ("draft:false" not in words or not i["draft"])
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
            self.assertEqual(N.main(["--owner", OWNER, "--order", self.goals], self.github), 0)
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

    def test_n6_ideas_go_by_goal_then_faults_then_what_frees_others_then_size_then_age(self):
        self.assertEqual(self.order(("book", "Small."), ("app", "Large."), ("site", "Small."), ("app", "Fault, large."),
                                    ("app", "Small."), ("app", "Frees #3, large."), ("app", "Small.")), [4, 6, 5, 7, 2, 3, 1])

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
        self.github.idea(1, "Mason: later. Until #9 is released.\n\nMason: taken. Small.")
        self.assertIn("Plan: owner/app#1", self.next())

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

    def test_n9_an_idea_that_a_blueprint_names_is_not_planned_again(self):
        for n, ref in enumerate(("Idea: #1", "Idea: owner/app#2"), 1):
            self.github.idea(n, "Mason: taken. Small.")
            self.github.blueprint(100 * n, ref + "\n\n## What and why")
            self.github.ticket(100 * n + 1, 100 * n)
        self.assertNotIn("Plan:", self.next())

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

    def test_n10_a_blueprint_on_the_bench_for_a_new_cost_says_that_it_waits_for_him(self):
        self.github.blueprint(100, "New cost: $5 a month", ["mason-ready", "mason-bench"])
        self.github.blueprint(110, "New cost: $5 a month, accepted by the owner", ["mason-ready", "mason-bench"])
        said = self.next()
        self.assertEqual(said.count("a new cost, so it waits for him"), 1)
        self.assertIn("Bench: owner/app#100 Blueprint 100 (a new cost, so it waits for him)", said)

    def test_n13_a_blueprint_that_was_written_and_never_cut_into_tickets_is_finished_before_a_new_one_is_planned(self):
        self.github.idea(1, "Mason: taken. Small.")
        self.github.blueprint(100, labels=["mason-bench"], repo="posts")
        self.assertIn("Finish: owner/posts#100 Blueprint 100", self.next())
        self.assertNotIn("Plan:", self.next())

    def test_n13_of_two_such_the_one_that_serves_the_higher_goal_comes_first(self):
        self.github.blueprint(100, repo="book")
        self.github.blueprint(110, repo="site")
        self.assertIn("Finish: owner/site#110", self.next())

    def test_n13_one_whose_tickets_are_filed_open_or_closed_is_not(self):
        for state in ("open", "closed"):
            with self.subTest(state=state):
                self.github = GitHub()
                self.github.blueprint(100, labels=["mason-bench"])
                self.github.ticket(101, 100, state=state)
                self.assertNotIn("Finish:", self.next())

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

    def test_n11_github_out_of_reach_is_said_and_nothing_is_guessed(self):
        def down(query, page):
            raise OSError("no route")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(N.main(["--owner", OWNER, "--order", ORDER], down), 3)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("no route", err.getvalue())

    def test_n11_a_search_that_github_cut_short_is_not_taken_for_the_whole(self):
        def partial(query, page):
            return {"total_count": 1, "incomplete_results": True, "items": []}
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertEqual(N.main(["--owner", OWNER, "--order", ORDER], partial), 3)
        self.assertIn("incomplete", err.getvalue())


if __name__ == "__main__":
    unittest.main()
