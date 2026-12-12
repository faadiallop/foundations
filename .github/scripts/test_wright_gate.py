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

BP_REF = "faadiallop/Apologetics-Bootcamp#194"
BP_KEY = BP_REF.lower()


def abroad_ticket(number, ref=BP_REF, blockers=(), labels=(), state="open"):
    refs = "\n".join("- " + b for b in blockers) or "none"
    body = "Blueprint: %s\n\n## What to build\nx\n\n## Blocked by\n\n%s\n" % (ref, refs)
    return issue(number, ["wright-ticket", *labels], body, state)


class C3BlueprintInAnotherRepo(unittest.TestCase):
    """C3: a ticket here whose blueprint is in another repo, `Blueprint: owner/repo#N`, is work."""

    HAND = {"sender": {"login": OWNER}}

    def go(self, issues, blueprints=None, token=True, remote=None):
        return G.decide("workflow_dispatch", self.HAND, OWNER, issues, [], token, remote or {},
                        {BP_KEY: True} if blueprints is None else blueprints)

    def test_c3_a_ready_ticket_of_a_blueprint_in_another_repo_starts_a_build(self):
        decision = self.go([abroad_ticket(116)])
        self.assertTrue(decision["start"])

    def test_c3_the_blueprint_is_named_with_its_repo(self):
        self.assertEqual(self.go([abroad_ticket(116)])["blueprint"], BP_REF)

    def test_c3_a_blueprint_that_is_not_open_and_unbenched_is_no_work(self):
        self.assertFalse(self.go([abroad_ticket(116)], {BP_KEY: False})["start"])

    def test_c3_a_blueprint_that_cannot_be_read_is_no_work(self):
        self.assertFalse(self.go([abroad_ticket(116)], {})["start"])

    def test_c3_the_blueprint_is_found_whatever_the_letter_case_of_the_ticket(self):
        self.assertTrue(self.go([abroad_ticket(116, ref="FAADIALLOP/apologetics-bootcamp#194")])["start"])

    def test_c3_a_started_ticket_of_such_a_blueprint_is_not_ready(self):
        for label in ("wright-building", "wright-bench"):
            with self.subTest(label=label):
                self.assertFalse(self.go([abroad_ticket(116, labels=[label])])["start"])

    def test_c3_a_closed_ticket_of_such_a_blueprint_is_not_ready(self):
        self.assertFalse(self.go([abroad_ticket(116, state="closed")])["start"])

    def test_c3_its_blockers_must_be_closed(self):
        open_blocker = [ticket(5, 10, labels=["wright-building"]), abroad_ticket(116, blockers=["#5"])]
        self.assertFalse(self.go(open_blocker)["start"])
        closed_blocker = [ticket(5, 10, state="closed"), abroad_ticket(116, blockers=["#5"])]
        self.assertTrue(self.go(closed_blocker)["start"])
        elsewhere = [abroad_ticket(116, blockers=["faadiallop/other#7"])]
        self.assertFalse(self.go(elsewhere)["start"])
        self.assertTrue(self.go(elsewhere, remote={"faadiallop/other#7": "closed"})["start"])

    def test_c3_the_repos_own_blueprints_come_before_those_in_other_repos(self):
        issues = [abroad_ticket(116), blueprint(900), ticket(901, 900)]
        self.assertEqual(self.go(issues)["blueprint"], 900)

    def test_c3_blueprints_in_other_repos_come_in_the_order_of_their_names(self):
        issues = [abroad_ticket(116, ref="faadiallop/zeta#5"), abroad_ticket(117, ref="faadiallop/alpha#9")]
        blueprints = {"faadiallop/zeta#5": True, "faadiallop/alpha#9": True}
        self.assertEqual(self.go(issues, blueprints)["blueprint"], "faadiallop/alpha#9")

    def test_c3_a_blueprint_in_another_repo_that_is_not_ready_is_passed_over(self):
        issues = [abroad_ticket(116, ref="faadiallop/alpha#9"), abroad_ticket(117, ref="faadiallop/zeta#5")]
        blueprints = {"faadiallop/alpha#9": False, "faadiallop/zeta#5": True}
        self.assertEqual(self.go(issues, blueprints)["blueprint"], "faadiallop/zeta#5")

    def test_c3_the_ticket_in_this_repo_is_benched_when_the_token_is_missing(self):
        decision = self.go([abroad_ticket(116)], token=False)
        self.assertFalse(decision["start"])
        self.assertEqual(decision["bench"], 116)
        self.assertIn("@" + OWNER, decision["comment"])
        self.assertIn("CLAUDE_CODE_OAUTH_TOKEN", decision["comment"])

    def test_c3_the_output_names_the_blueprint_as_a_reference(self):
        self.assertEqual(G.outputs(self.go([abroad_ticket(116)])), "start=true\nblueprint=%s\n" % BP_REF)
        self.assertEqual(G.outputs(run("workflow_dispatch", {"sender": {"login": OWNER}})),
                         "start=true\nblueprint=#10\n")
        self.assertEqual(G.outputs(self.go([])), "start=false\nblueprint=\n")


class C3ReadBlueprints(unittest.TestCase):
    """C3: a blueprint in another repo is read through the API; one that cannot be read is said so."""

    def fetch(self, answers):
        def fetch(path):
            answer = answers[path]
            if isinstance(answer, Exception):
                raise answer
            return answer
        return fetch

    def read(self, answers):
        said = []
        got = G.read_blueprints([abroad_ticket(116)], self.fetch(answers), said.append)
        return got, said

    PATH = "repos/faadiallop/apologetics-bootcamp/issues/194"

    def test_c3_an_open_blueprint_not_on_the_bench_is_ready(self):
        got, _ = self.read({self.PATH: {"state": "open", "labels": [{"name": "wright-blueprint"}]}})
        self.assertEqual(got, {BP_KEY: True})

    def test_c3_a_closed_or_benched_blueprint_is_not_ready(self):
        for answer in ({"state": "closed", "labels": []}, {"state": "open", "labels": [{"name": "wright-bench"}]}):
            with self.subTest(answer=answer):
                self.assertEqual(self.read({self.PATH: answer})[0], {BP_KEY: False})

    def test_c3_a_blueprint_that_cannot_be_read_is_left_out_and_said_in_the_log(self):
        got, said = self.read({self.PATH: ValueError("404")})
        self.assertEqual(got, {})
        self.assertEqual(len(said), 1)
        self.assertIn(BP_REF.lower(), said[0].lower())
        self.assertIn("cannot be read", said[0])

    def test_c3_issues_of_this_repo_read_nothing(self):
        self.assertEqual(G.read_blueprints([blueprint(10), ticket(11, 10)], self.fetch({}), print), {})


class C3DecidesAfresh(unittest.TestCase):
    """C3: run twice, the gate script decides from the issues as they are at each run."""

    def run_main(self, issues):
        import json, os, tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            event, out = os.path.join(tmp, "event.json"), os.path.join(tmp, "out")
            Path(event).write_text(json.dumps({"sender": {"login": OWNER}}))
            env = {"REPO": "faadiallop/x", "OWNER": OWNER, "GITHUB_EVENT_PATH": event,
                   "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_OUTPUT": out, "HAS_TOKEN": "true"}
            pages = lambda path: issues if "/issues" in path else []
            with mock.patch.dict(os.environ, env), mock.patch.object(G, "pages", pages), \
                    mock.patch.object(G, "read_other_repos", lambda i: {}), \
                    mock.patch.object(G, "read_blueprints", lambda i, *a: {}), \
                    mock.patch("builtins.print"):
                G.main()
            return Path(out).read_text()

    def test_c3_the_second_run_sees_that_the_work_is_done(self):
        self.assertEqual(self.run_main([blueprint(10), ticket(11, 10)]), "start=true\nblueprint=#10\n")
        waiting = [blueprint(10), ticket(11, 10, state="closed")]  # all closed, no pull request: waits for review
        self.assertEqual(self.run_main(waiting), "start=true\nblueprint=#10\n")
        self.assertEqual(self.run_main([blueprint(10, ["wright-bench"]), ticket(11, 10)]), "start=false\nblueprint=\n")

    def test_c3_the_run_takes_the_lowest_blueprint_ready_at_that_moment(self):
        both = [blueprint(10), ticket(11, 10), blueprint(30), ticket(31, 30)]
        self.assertEqual(self.run_main(both), "start=true\nblueprint=#10\n")
        first_taken = [blueprint(10), ticket(11, 10, labels=["wright-building"]), blueprint(30), ticket(31, 30)]
        self.assertEqual(self.run_main(first_taken), "start=true\nblueprint=#30\n")


class C1SaysWhatItDecided(unittest.TestCase):
    """C1: the gate prints one line to the log for each decision. The output file keeps its two lines."""

    def run_main(self, event_name, event, issues, token="true", extra_env=None):
        import io, json, os, tempfile
        from contextlib import redirect_stderr, redirect_stdout
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            path, out = os.path.join(tmp, "event.json"), os.path.join(tmp, "out")
            Path(path).write_text(json.dumps(event))
            env = {"REPO": "faadiallop/x", "OWNER": OWNER, "GITHUB_EVENT_PATH": path,
                   "GITHUB_EVENT_NAME": event_name, "GITHUB_OUTPUT": out, "HAS_TOKEN": token, **(extra_env or {})}
            pages = lambda p: issues if "/issues?" in p else []
            posts = lambda *a: ""
            err, std = io.StringIO(), io.StringIO()
            with mock.patch.dict(os.environ, env), mock.patch.object(G, "pages", pages), \
                    mock.patch.object(G, "gh", posts), \
                    mock.patch.object(G, "read_other_repos", lambda i: {}), \
                    mock.patch.object(G, "read_blueprints", lambda i, *a: {}), \
                    redirect_stderr(err), redirect_stdout(std):
                G.main()
            return err.getvalue(), std.getvalue(), Path(out).read_text()

    def test_c1_a_start_names_the_event_the_owner_and_the_blueprint(self):
        log, _, out = self.run_main("issues", labeled(OWNER, "wright-ready"), READY)
        self.assertEqual(log.count("\n"), 1)
        self.assertIn("issues", log)
        self.assertIn("labeled", log)
        self.assertIn("owner=yes", log)
        self.assertIn("starts blueprint #10", log)
        self.assertEqual(out, "start=true\nblueprint=#10\n")

    def test_c1_nothing_ready_is_said(self):
        log, _, out = self.run_main("workflow_dispatch", {"sender": {"login": OWNER}}, [blueprint(10, ["wright-bench"]), ticket(11, 10)])
        self.assertEqual(log.count("\n"), 1)
        self.assertIn("workflow_dispatch", log)
        self.assertIn("owner=yes", log)
        self.assertIn("nothing is ready", log)

    def test_c1_an_event_not_sent_by_the_owner_says_so(self):
        log, _, out = self.run_main("issues", labeled("stranger", "wright-ready"), READY)
        self.assertEqual(log.count("\n"), 1)
        self.assertIn("owner=no", log)
        self.assertIn("starts nothing", log)
        self.assertEqual(out, "start=false\nblueprint=\n")

    def test_c1_the_issue_put_on_the_bench_is_named(self):
        log, _, out = self.run_main("workflow_dispatch", {"sender": {"login": OWNER}}, READY, token="false")
        self.assertEqual(log.count("\n"), 1)
        self.assertIn("owner=yes", log)
        self.assertIn("benches #10", log)

    def test_c1_the_decision_is_said_again_at_each_run(self):
        first, _, _ = self.run_main("workflow_dispatch", {"sender": {"login": OWNER}}, READY)
        second, _, _ = self.run_main("workflow_dispatch", {"sender": {"login": OWNER}}, [blueprint(10, ["wright-bench"]), ticket(11, 10)])
        self.assertIn("starts blueprint #10", first)
        self.assertIn("nothing is ready", second)

    def test_c3_no_line_holds_a_token(self):
        secret = "ghp_SECRETVALUE123"
        env = {"GH_TOKEN": secret, "CLAUDE_CODE_OAUTH_TOKEN": secret, "WRIGHT_START_TOKEN": secret}
        for token in ("true", "false"):
            log, std, _ = self.run_main("workflow_dispatch", {"sender": {"login": OWNER}}, READY, token, env)
            self.assertTrue(log)
            self.assertNotIn(secret, log + std)


if __name__ == "__main__":
    unittest.main()
