"""Tests for wright_gate.py. Run: python3 -I -B -m unittest discover -s .github/scripts -p test_wright_gate.py"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wright_gate as G  # noqa: E402

OWNER = "faadiallop"


def issue(number, labels, body="", state="open"):
    return {"number": number, "state": state, "body": body,
            "labels": [{"name": n} for n in labels]}


def blueprint(number, labels=()):
    return issue(number, ["wright-blueprint", *labels])


def ticket(number, bp, blockers=(), labels=(), state="open"):
    refs = "\n".join("- #%d" % b for b in blockers) or "none"
    body = "Blueprint: #%d\n\n## What to build\nx\n\n## Blocked by\n\n%s\n" % (bp, refs)
    return issue(number, ["wright-ticket", *labels], body, state)


# One blueprint with one ticket ready to build.
READY = [blueprint(10), ticket(11, 10)]
# Nothing ready: the one ticket is closed and its pull request is open.
IDLE = [blueprint(10), ticket(11, 10, state="closed")]
IDLE_PRS = [{"number": 20, "head": {"ref": "wright/b10"}}]


def labeled(sender, label, name="wright-blueprint", action="labeled"):
    return {"action": action, "sender": {"login": sender}, "label": {"name": label},
            "issue": {"number": 10, "labels": [{"name": name}, {"name": label}]}}


def run(event_name, event, issues=READY, pulls=(), token=True):
    return G.decide(event_name, event, OWNER, issues, list(pulls), token)


class C2Sender(unittest.TestCase):
    """C2: the gate starts a build at the owner's own hand only."""

    def test_c2_owner_adds_wright_ready(self):
        self.assertTrue(run("issues", labeled(OWNER, "wright-ready"))["start"])

    def test_c2_owner_takes_off_wright_bench(self):
        event = labeled(OWNER, "wright-bench", action="unlabeled")
        self.assertTrue(run("issues", event)["start"])

    def test_c2_owner_starts_by_hand(self):
        event = {"sender": {"login": OWNER}}
        self.assertTrue(run("workflow_dispatch", event)["start"])

    def test_c2_owner_start_signal_from_another_repo_is_a_start_by_hand_with_an_input(self):
        event = {"sender": {"login": OWNER}, "inputs": {"closed": "faadiallop/other#7"}}
        self.assertTrue(run("workflow_dispatch", event)["start"])

    def test_c2_a_repository_dispatch_starts_none(self):
        event = {"action": "wright-start", "sender": {"login": OWNER}}
        self.assertFalse(run("repository_dispatch", event)["start"])

    def test_c2_other_sender_starts_none_on_any_event(self):
        cases = [("issues", labeled("stranger", "wright-ready")),
                 ("issues", labeled("stranger", "wright-bench", action="unlabeled")),
                 ("workflow_dispatch", {"sender": {"login": "stranger"}}),
                 ("workflow_dispatch", {"sender": {"login": "stranger"}, "inputs": {"closed": "faadiallop/other#7"}})]
        for name, event in cases:
            with self.subTest(name=name, event=event):
                self.assertFalse(run(name, event)["start"])

    def test_c2_other_sender_does_not_bench_either(self):
        self.assertIsNone(run("issues", labeled("stranger", "wright-ready"), token=False)["bench"])

    def test_c2_owner_with_another_label_starts_none(self):
        self.assertFalse(run("issues", labeled(OWNER, "bug"))["start"])
        self.assertFalse(run("issues", labeled(OWNER, "wright-bench"))["start"])  # added, not taken off
        self.assertFalse(run("issues", labeled(OWNER, "wright-ready", action="unlabeled"))["start"])

    def test_c2_wright_ready_on_an_issue_that_is_no_blueprint_starts_none(self):
        self.assertFalse(run("issues", labeled(OWNER, "wright-ready", name="wright-ticket"))["start"])

    def test_c2_any_other_event_starts_none(self):
        self.assertFalse(run("push", {"sender": {"login": OWNER}})["start"])


class C3Work(unittest.TestCase):
    """C3: no agent without a ticket ready or a blueprint waiting for its review or pull request."""

    HAND = {"sender": {"login": OWNER}}

    def go(self, issues, pulls=()):
        return run("workflow_dispatch", self.HAND, issues, pulls)

    def test_c3_empty_repo_starts_none(self):
        self.assertFalse(self.go([])["start"])

    def test_c3_unstarted_ticket_with_no_blockers_is_ready(self):
        decision = self.go(READY)
        self.assertTrue(decision["start"])
        self.assertEqual(decision["blueprint"], 10)

    def test_c3_ticket_with_an_open_blocker_is_not_ready(self):
        issues = [blueprint(10), ticket(11, 10, labels=["wright-building"]), ticket(12, 10, blockers=[11])]
        self.assertFalse(self.go(issues)["start"])

    def test_c3_ticket_whose_blockers_are_all_closed_is_ready(self):
        issues = [blueprint(10), ticket(11, 10, state="closed"), ticket(12, 10, blockers=[11])]
        self.assertTrue(self.go(issues)["start"])

    def test_c3_ticket_with_one_blocker_closed_and_one_open_is_not_ready(self):
        issues = [blueprint(10), ticket(11, 10, state="closed"), ticket(12, 10, labels=["wright-bench"]),
                  ticket(13, 10, blockers=[11, 12])]
        self.assertFalse(self.go(issues)["start"])

    def test_c3_started_tickets_are_not_ready(self):
        for label in ("wright-building", "wright-bench"):
            with self.subTest(label=label):
                self.assertFalse(self.go([blueprint(10), ticket(11, 10, labels=[label])])["start"])

    def test_c3_closed_ticket_is_not_ready(self):
        self.assertFalse(self.go([blueprint(10), ticket(11, 10, state="closed")], IDLE_PRS)["start"])

    def test_c3_blueprint_with_all_tickets_closed_and_no_pull_request_waits(self):
        decision = self.go(IDLE, [])
        self.assertTrue(decision["start"])
        self.assertEqual(decision["blueprint"], 10)

    def test_c3_blueprint_with_a_pull_request_waits_for_nothing(self):
        self.assertFalse(self.go(IDLE, IDLE_PRS)["start"])

    def test_c3_blueprint_that_is_closed_or_on_the_bench_waits_for_nothing(self):
        self.assertFalse(self.go([issue(10, ["wright-blueprint"], state="closed"), ticket(11, 10, state="closed")])["start"])
        self.assertFalse(self.go([blueprint(10, ["wright-bench"]), ticket(11, 10, state="closed")])["start"])

    def test_c3_blueprint_with_no_tickets_filed_waits_for_nothing(self):
        self.assertFalse(self.go([blueprint(10)])["start"])

    def test_c3_the_lowest_numbered_blueprint_with_work_is_named(self):
        issues = [blueprint(10), ticket(11, 10, state="closed"), blueprint(30), ticket(31, 30),
                  blueprint(50), ticket(51, 50)]
        pulls = [{"number": 20, "head": {"ref": "wright/b10"}}]
        self.assertEqual(self.go(issues, pulls)["blueprint"], 30)

    def test_c3_pull_requests_in_the_issue_list_are_not_issues(self):
        pr = issue(12, ["wright-ticket"], "Blueprint: #10\n\n## Blocked by\n\nnone\n")
        pr["pull_request"] = {"url": "x"}
        self.assertFalse(self.go([blueprint(10), pr])["start"])


class C4Token(unittest.TestCase):
    """C4: a missing token benches the blueprint, by name, and starts no agent."""

    HAND = {"sender": {"login": OWNER}}

    def test_c4_token_missing_and_work_ready_benches_the_blueprint_and_names_the_owner(self):
        decision = run("workflow_dispatch", self.HAND, READY, token=False)
        self.assertFalse(decision["start"])
        self.assertEqual(decision["bench"], 10)
        self.assertIn("@" + OWNER, decision["comment"])
        self.assertIn("CLAUDE_CODE_OAUTH_TOKEN", decision["comment"])

    def test_c4_token_missing_benches_the_lowest_numbered_blueprint_with_work(self):
        issues = [blueprint(10), ticket(11, 10, state="closed"), blueprint(30), ticket(31, 30)]
        pulls = [{"number": 20, "head": {"ref": "wright/b10"}}]
        self.assertEqual(run("workflow_dispatch", self.HAND, issues, pulls, token=False)["bench"], 30)

    def test_c4_token_missing_and_no_work_passes_and_does_nothing(self):
        decision = run("workflow_dispatch", self.HAND, IDLE, IDLE_PRS, token=False)
        self.assertFalse(decision["start"])
        self.assertIsNone(decision["bench"])
        self.assertIsNone(decision["comment"])

    def test_c4_token_present_benches_nothing(self):
        decision = run("workflow_dispatch", self.HAND, READY, token=True)
        self.assertTrue(decision["start"])
        self.assertIsNone(decision["bench"])


def elsewhere_ticket(number, bp, refs, labels=()):
    body = "Blueprint: #%d\n\n## What to build\nx\n\n## Blocked by\n\n%s\n" % (bp, "\n".join("- " + r for r in refs))
    return issue(number, ["wright-ticket", *labels], body)


class C11OtherRepo(unittest.TestCase):
    """C11: a blocker in another repo counts as closed when it reads closed, or when the signal names it."""

    HAND = {"sender": {"login": OWNER}}
    ISSUES = [blueprint(10), elsewhere_ticket(11, 10, ["faadiallop/other#7"])]

    def signal(self, closed):
        return {"sender": {"login": OWNER}, "inputs": {"closed": closed}}

    def go(self, event, event_name, remote=None):
        return G.decide(event_name, event, OWNER, self.ISSUES, [], True, remote or {})

    def test_c11_a_blocker_read_closed_in_the_other_repo_is_closed(self):
        self.assertTrue(self.go(self.HAND, "workflow_dispatch", {"faadiallop/other#7": "closed"})["start"])

    def test_c11_a_blocker_read_open_is_not_closed(self):
        self.assertFalse(self.go(self.HAND, "workflow_dispatch", {"faadiallop/other#7": "open"})["start"])

    def test_c11_a_blocker_that_cannot_be_read_is_not_closed(self):
        self.assertFalse(self.go(self.HAND, "workflow_dispatch", {})["start"])

    def test_c11_a_signal_that_names_the_blocker_closes_it(self):
        decision = self.go(self.signal("faadiallop/other#7"), "workflow_dispatch", {"faadiallop/other#7": "open"})
        self.assertTrue(decision["start"])
        self.assertEqual(decision["blueprint"], 10)

    def test_c11_a_signal_names_the_blocker_whatever_the_letter_case(self):
        self.assertTrue(self.go(self.signal("FaadiaLLop/Other#7"), "workflow_dispatch")["start"])

    def test_c11_a_hand_start_with_an_empty_input_closes_nothing(self):
        self.assertFalse(self.go(self.signal(""), "workflow_dispatch")["start"])

    def test_c11_a_signal_that_names_another_issue_closes_nothing(self):
        self.assertFalse(self.go(self.signal("faadiallop/other#8"), "workflow_dispatch")["start"])

    def test_c11_a_signal_does_not_close_an_issue_of_this_repo_with_the_same_number(self):
        issues = [blueprint(10), ticket(7, 10, labels=["wright-building"]), ticket(11, 10, blockers=[7])]
        event = self.signal("faadiallop/other#7")
        self.assertFalse(G.decide("workflow_dispatch", event, OWNER, issues, [], True, {})["start"])

    def test_c11_every_blocker_must_be_closed_here_and_there(self):
        issues = [blueprint(10), ticket(5, 10, labels=["wright-bench"]),
                  elsewhere_ticket(11, 10, ["faadiallop/other#7", "#5"])]
        self.assertFalse(G.decide("workflow_dispatch", self.HAND, OWNER, issues, [], True,
                                  {"faadiallop/other#7": "closed"})["start"])


if __name__ == "__main__":
    unittest.main()
