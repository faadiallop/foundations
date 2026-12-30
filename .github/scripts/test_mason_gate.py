import datetime
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mason_gate as G  # noqa: E402
from fake_github import BEGAN, Build, WORKFLOW  # noqa: E402
import mason_begin as B  # noqa: E402
import mason_cap as C  # noqa: E402
import mason_record as R  # noqa: E402

OWNER = "faadiallop"


def issue(number, labels, body="", state="open"):
    return {"number": number, "state": state, "body": body,
            "labels": [{"name": n} for n in labels]}


def blueprint(number, labels=()):
    return issue(number, ["mason-blueprint", *labels])


def ticket(number, bp, blockers=(), labels=(), state="open"):
    refs = "\n".join("- #%d" % b for b in blockers) or "none"
    body = "Blueprint: #%d\n\n## What to build\nx\n\n## Blocked by\n\n%s\n" % (bp, refs)
    return issue(number, ["mason-ticket", *labels], body, state)


def his_number(*args):
    source = {"body": "New cost: $0\nBuilding cap: $22", "author": {"login": OWNER}, "lastEditedAt": None, "editor": None}
    return json.dumps({"data": {"repository": {"issue": source}}}) if args[0] == "graphql" else (
        json.dumps({"html_url": ""}))


READY = [blueprint(10), ticket(11, 10)]
IDLE = [blueprint(10), ticket(11, 10, state="closed")]
IDLE_PRS = [{"number": 20, "head": {"ref": "mason/b10"}}]


def labeled(sender, label, name="mason-blueprint", action="labeled"):
    return {"action": action, "sender": {"login": sender}, "label": {"name": label},
            "issue": {"number": 10, "labels": [{"name": name}, {"name": label}]}}


def run(event_name, event, issues=READY, pulls=(), token=True):
    return G.decide(event_name, event, OWNER, issues, list(pulls), token)


class C2Sender(unittest.TestCase):

    def test_c2_owner_adds_mason_ready(self):
        self.assertTrue(run("issues", labeled(OWNER, "mason-ready"))["start"])

    def test_c2_owner_takes_off_mason_bench(self):
        event = labeled(OWNER, "mason-bench", action="unlabeled")
        self.assertTrue(run("issues", event)["start"])

    def test_c2_owner_starts_by_hand(self):
        event = {"sender": {"login": OWNER}}
        self.assertTrue(run("workflow_dispatch", event)["start"])

    def test_c2_owner_start_signal_from_another_repo_is_a_start_by_hand_with_an_input(self):
        event = {"sender": {"login": OWNER}, "inputs": {"closed": "faadiallop/other#7"}}
        self.assertTrue(run("workflow_dispatch", event)["start"])

    def test_c2_a_repository_dispatch_starts_none(self):
        event = {"action": "mason-start", "sender": {"login": OWNER}}
        self.assertFalse(run("repository_dispatch", event)["start"])

    def test_c2_other_sender_starts_none_on_any_event(self):
        cases = [("issues", labeled("stranger", "mason-ready")),
                 ("issues", labeled("stranger", "mason-bench", action="unlabeled")),
                 ("workflow_dispatch", {"sender": {"login": "stranger"}}),
                 ("workflow_dispatch", {"sender": {"login": "stranger"}, "inputs": {"closed": "faadiallop/other#7"}})]
        for name, event in cases:
            with self.subTest(name=name, event=event):
                self.assertFalse(run(name, event)["start"])

    def test_c2_other_sender_does_not_bench_either(self):
        self.assertIsNone(run("issues", labeled("stranger", "mason-ready"), token=False)["bench"])

    def test_c2_owner_with_another_label_starts_none(self):
        self.assertFalse(run("issues", labeled(OWNER, "bug"))["start"])
        self.assertFalse(run("issues", labeled(OWNER, "mason-bench"))["start"])
        self.assertFalse(run("issues", labeled(OWNER, "mason-ready", action="unlabeled"))["start"])

    def test_c2_mason_ready_on_an_issue_that_is_no_blueprint_starts_none(self):
        self.assertFalse(run("issues", labeled(OWNER, "mason-ready", name="mason-ticket"))["start"])

    def test_c2_any_other_event_starts_none(self):
        self.assertFalse(run("push", {"sender": {"login": OWNER}})["start"])


class C3Work(unittest.TestCase):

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
        issues = [blueprint(10), ticket(11, 10, labels=["mason-building"]), ticket(12, 10, blockers=[11])]
        self.assertFalse(self.go(issues)["start"])

    def test_c3_ticket_whose_blockers_are_all_closed_is_ready(self):
        issues = [blueprint(10), ticket(11, 10, state="closed"), ticket(12, 10, blockers=[11])]
        self.assertTrue(self.go(issues)["start"])

    def test_c3_ticket_with_one_blocker_closed_and_one_open_is_not_ready(self):
        issues = [blueprint(10), ticket(11, 10, state="closed"), ticket(12, 10, labels=["mason-bench"]),
                  ticket(13, 10, blockers=[11, 12])]
        self.assertFalse(self.go(issues)["start"])

    def test_c3_started_tickets_are_not_ready(self):
        for label in ("mason-building", "mason-bench"):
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
        self.assertFalse(self.go([issue(10, ["mason-blueprint"], state="closed"), ticket(11, 10, state="closed")])["start"])
        self.assertFalse(self.go([blueprint(10, ["mason-bench"]), ticket(11, 10, state="closed")])["start"])

    def test_c3_blueprint_with_no_tickets_filed_waits_for_nothing(self):
        self.assertFalse(self.go([blueprint(10)])["start"])

    def test_c3_the_lowest_numbered_blueprint_with_work_is_named(self):
        issues = [blueprint(10), ticket(11, 10, state="closed"), blueprint(30), ticket(31, 30),
                  blueprint(50), ticket(51, 50)]
        pulls = [{"number": 20, "head": {"ref": "mason/b10"}}]
        self.assertEqual(self.go(issues, pulls)["blueprint"], 30)

    def test_c3_pull_requests_in_the_issue_list_are_not_issues(self):
        pr = issue(12, ["mason-ticket"], "Blueprint: #10\n\n## Blocked by\n\nnone\n")
        pr["pull_request"] = {"url": "x"}
        self.assertFalse(self.go([blueprint(10), pr])["start"])


class C4Token(unittest.TestCase):

    HAND = {"sender": {"login": OWNER}}

    def test_c4_token_missing_and_work_ready_benches_the_blueprint_and_names_the_owner(self):
        decision = run("workflow_dispatch", self.HAND, READY, token=False)
        self.assertFalse(decision["start"])
        self.assertEqual(decision["bench"], 10)
        self.assertIn("CLAUDE_CODE_OAUTH_TOKEN", decision["why"])
        self.assertIn("off #10", decision["can"])

    def test_c4_token_missing_benches_the_lowest_numbered_blueprint_with_work(self):
        issues = [blueprint(10), ticket(11, 10, state="closed"), blueprint(30), ticket(31, 30)]
        pulls = [{"number": 20, "head": {"ref": "mason/b10"}}]
        self.assertEqual(run("workflow_dispatch", self.HAND, issues, pulls, token=False)["bench"], 30)

    def test_c4_token_missing_and_no_work_passes_and_does_nothing(self):
        decision = run("workflow_dispatch", self.HAND, IDLE, IDLE_PRS, token=False)
        self.assertFalse(decision["start"])
        self.assertIsNone(decision["bench"])
        self.assertIsNone(decision["why"])

    def test_c4_token_present_benches_nothing(self):
        decision = run("workflow_dispatch", self.HAND, READY, token=True)
        self.assertTrue(decision["start"])
        self.assertIsNone(decision["bench"])


def elsewhere_ticket(number, bp, refs, labels=()):
    body = "Blueprint: #%d\n\n## What to build\nx\n\n## Blocked by\n\n%s\n" % (bp, "\n".join("- " + r for r in refs))
    return issue(number, ["mason-ticket", *labels], body)


class C11OtherRepo(unittest.TestCase):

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
        issues = [blueprint(10), ticket(7, 10, labels=["mason-building"]), ticket(11, 10, blockers=[7])]
        event = self.signal("faadiallop/other#7")
        self.assertFalse(G.decide("workflow_dispatch", event, OWNER, issues, [], True, {})["start"])

    def test_c11_every_blocker_must_be_closed_here_and_there(self):
        issues = [blueprint(10), ticket(5, 10, labels=["mason-bench"]),
                  elsewhere_ticket(11, 10, ["faadiallop/other#7", "#5"])]
        self.assertFalse(G.decide("workflow_dispatch", self.HAND, OWNER, issues, [], True,
                                  {"faadiallop/other#7": "closed"})["start"])

BP_REF = "faadiallop/Apologetics-Bootcamp#194"
BP_KEY = BP_REF.lower()


def abroad_ticket(number, ref=BP_REF, blockers=(), labels=(), state="open"):
    refs = "\n".join("- " + b for b in blockers) or "none"
    body = "Blueprint: %s\n\n## What to build\nx\n\n## Blocked by\n\n%s\n" % (ref, refs)
    return issue(number, ["mason-ticket", *labels], body, state)


class C3BlueprintInAnotherRepo(unittest.TestCase):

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
        for label in ("mason-building", "mason-bench"):
            with self.subTest(label=label):
                self.assertFalse(self.go([abroad_ticket(116, labels=[label])])["start"])

    def test_c3_a_closed_ticket_of_such_a_blueprint_is_not_ready(self):
        self.assertFalse(self.go([abroad_ticket(116, state="closed")])["start"])

    def test_c3_its_blockers_must_be_closed(self):
        open_blocker = [ticket(5, 10, labels=["mason-building"]), abroad_ticket(116, blockers=["#5"])]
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
        self.assertIn("CLAUDE_CODE_OAUTH_TOKEN", decision["why"])
        self.assertIn("off #116", decision["can"])

    def test_c3_the_output_names_the_blueprint_as_a_reference(self):
        self.assertEqual(G.outputs(self.go([abroad_ticket(116)])), "start=true\nblueprint=%s\n" % BP_REF)
        self.assertEqual(G.outputs(run("workflow_dispatch", {"sender": {"login": OWNER}})),
                         "start=true\nblueprint=#10\n")
        self.assertEqual(G.outputs(self.go([])), "start=false\nblueprint=\n")


class C3ReadBlueprints(unittest.TestCase):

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
        got, _ = self.read({self.PATH: {"state": "open", "labels": [{"name": "mason-blueprint"}]}})
        self.assertEqual(got, {BP_KEY: True})

    def test_c3_a_closed_or_benched_blueprint_is_not_ready(self):
        for answer in ({"state": "closed", "labels": []}, {"state": "open", "labels": [{"name": "mason-bench"}]}):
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

    def run_main(self, issues):
        import os, tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            event, out = os.path.join(tmp, "event.json"), os.path.join(tmp, "out")
            Path(event).write_text(json.dumps({"sender": {"login": OWNER}}))
            env = {"REPO": "faadiallop/x", "OWNER": OWNER, "GITHUB_EVENT_PATH": event,
                   "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_OUTPUT": out, "HAS_TOKEN": "true"}
            pages = lambda path: issues if "/issues?" in path else []
            with mock.patch.dict(os.environ, env), mock.patch.object(G, "pages", pages), \
                    mock.patch.object(G, "gh", his_number), \
                    mock.patch.object(G, "read_other_repos", lambda i: {}), \
                    mock.patch.object(G, "read_blueprints", lambda i, *a: {}), \
                    mock.patch("builtins.print"):
                G.main()
            return Path(out).read_text()

    def test_c3_the_second_run_sees_that_the_work_is_done(self):
        self.assertEqual(self.run_main([blueprint(10), ticket(11, 10)]), "start=true\nblueprint=#10\n")
        waiting = [blueprint(10), ticket(11, 10, state="closed")]
        self.assertEqual(self.run_main(waiting), "start=true\nblueprint=#10\n")
        self.assertEqual(self.run_main([blueprint(10, ["mason-bench"]), ticket(11, 10)]), "start=false\nblueprint=\n")

    def test_c3_the_run_takes_the_lowest_blueprint_ready_at_that_moment(self):
        both = [blueprint(10), ticket(11, 10), blueprint(30), ticket(31, 30)]
        self.assertEqual(self.run_main(both), "start=true\nblueprint=#10\n")
        first_taken = [blueprint(10), ticket(11, 10, labels=["mason-building"]), blueprint(30), ticket(31, 30)]
        self.assertEqual(self.run_main(first_taken), "start=true\nblueprint=#30\n")


class C1SaysWhatItDecided(unittest.TestCase):
    def run_main(self, event_name, event, issues, token="true", extra_env=None):
        import io, os, tempfile
        from contextlib import redirect_stderr, redirect_stdout
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            path, out = os.path.join(tmp, "event.json"), os.path.join(tmp, "out")
            Path(path).write_text(json.dumps(event))
            env = {"REPO": "faadiallop/x", "OWNER": OWNER, "GITHUB_EVENT_PATH": path,
                   "GITHUB_EVENT_NAME": event_name, "GITHUB_OUTPUT": out, "HAS_TOKEN": token, **(extra_env or {})}
            pages = lambda p: issues if "/issues?" in p else []
            err, std = io.StringIO(), io.StringIO()
            with mock.patch.dict(os.environ, env), mock.patch.object(G, "pages", pages), \
                    mock.patch.object(G, "gh", his_number), \
                    mock.patch.object(G, "read_other_repos", lambda i: {}), \
                    mock.patch.object(G, "read_blueprints", lambda i, *a: {}), \
                    redirect_stderr(err), redirect_stdout(std):
                G.main()
            return err.getvalue(), std.getvalue(), Path(out).read_text()

    def test_c1_a_start_names_the_event_the_owner_and_the_blueprint(self):
        log, _, out = self.run_main("issues", labeled(OWNER, "mason-ready"), READY)
        self.assertEqual(log.count("\n"), 1)
        self.assertIn("issues", log)
        self.assertIn("labeled", log)
        self.assertIn("owner=yes", log)
        self.assertIn("starts blueprint #10", log)
        self.assertEqual(out, "start=true\nblueprint=#10\n")

    def test_c1_nothing_ready_is_said(self):
        log, _, out = self.run_main("workflow_dispatch", {"sender": {"login": OWNER}}, [blueprint(10, ["mason-bench"]), ticket(11, 10)])
        self.assertEqual(log.count("\n"), 1)
        self.assertIn("workflow_dispatch", log)
        self.assertIn("owner=yes", log)
        self.assertIn("nothing is ready", log)

    def test_c1_an_event_not_sent_by_the_owner_says_so(self):
        log, _, out = self.run_main("issues", labeled("stranger", "mason-ready"), READY)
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
        second, _, _ = self.run_main("workflow_dispatch", {"sender": {"login": OWNER}}, [blueprint(10, ["mason-bench"]), ticket(11, 10)])
        self.assertIn("starts blueprint #10", first)
        self.assertIn("nothing is ready", second)

    def test_c3_no_line_holds_a_token(self):
        secret = "ghp_SECRETVALUE123"
        env = {"GH_TOKEN": secret, "CLAUDE_CODE_OAUTH_TOKEN": secret, "MASON_START_TOKEN": secret}
        for token in ("true", "false"):
            log, std, _ = self.run_main("workflow_dispatch", {"sender": {"login": OWNER}}, READY, token, env)
            self.assertTrue(log)
            self.assertNotIn(secret, log + std)


class T229C24Cap(Build):

    HAND = {"sender": {"login": OWNER}}

    def gate(self, **env):
        self.assertEqual(self.run_script(G, payload=self.HAND, **{"HAS_TOKEN": "true", **env}), 0)
        return self.outputs()

    def assert_refused(self, *words, number=10):
        self.assertEqual(self.gate(), {"start": "false", "blueprint": ""})
        self.assertIn("mason-bench", self.github.labels(number))
        said = self.github.bodies(number)
        self.assertEqual(len(said), 1)
        for word in ("@" + OWNER, *words):
            self.assertIn(word, said[0])
        return said[0]

    def test_c24_a_blueprint_with_a_number_that_he_wrote_starts_and_nothing_is_said(self):
        for cap in ("$22", "$22.50"):
            self.github.blueprint(10, cap=cap)
            self.assertEqual(self.gate(), {"start": "true", "blueprint": "#10"})
        self.assertEqual(self.github.writes, [])

    def test_c24_so_does_one_that_he_edited_last(self):
        self.github.edited(10, OWNER)
        self.assertEqual(self.gate()["start"], "true")

    def test_c24_one_with_no_number_goes_on_the_bench_with_a_number_for_the_tickets_still_open(self):
        self.github.blueprint(10, cap=None)
        self.github.ticket(12)
        self.github.ticket(13, state="closed")
        self.assert_refused("no building cap", "Building cap: $8.00", "2 tickets", "$10 an hour")

    def test_c24_one_whose_tickets_are_all_closed_is_counted_as_a_build_with_none(self):
        self.github.blueprint(10, cap=None)
        self.github.ticket(11, state="closed")
        self.assert_refused("Building cap: $4.00")

    def test_c24_one_that_duet_builds_gets_no_lead_here(self):
        self.github.blueprint(10, cap="none, built in Duet")
        self.assert_refused("built in Duet", "Building cap: $6.00")

    def test_c24_one_last_edited_from_another_account_gets_no_lead(self):
        for other in ("stranger", "claude", "github-actions"):
            with self.subTest(other=other):
                self.setUp()
                self.github.edited(10, other)
                self.assert_refused("last edited", "`%s`" % other, "Building cap: $6.00")

    def test_c24_nor_does_one_written_from_another_account_though_he_edited_it_last(self):
        self.github.edited(10, OWNER, author="stranger")
        self.assert_refused("written", "`stranger`", "Building cap: $6.00")

    def test_c24_one_written_from_another_account_is_to_be_filed_again_and_the_old_one_closed(self):
        self.github.edited(10, OWNER, author="stranger")
        said = self.assert_refused("File the blueprint again, its tickets with it, from your own account",
                                   "`Building cap: $6.00`", "mark the new one `mason-ready`, and close the old one")
        self.assertNotIn("take `mason-bench` off", said)

    def test_c24_nor_does_one_whose_last_editor_github_cannot_say(self):
        def no_answer():
            self.github.no_graphql = True
        for name, setup in (("no answer", no_answer), ("an account that is gone", lambda: self.github.edited(10, None)),
                            ("a writer who is gone", lambda: self.github.edited(10, OWNER, author=None))):
            with self.subTest(name=name):
                self.setUp()
                setup()
                self.assert_refused("could not say", "Building cap: $6.00")

    def test_c24_an_answer_github_does_not_give_benches_one_blueprint_and_not_each(self):
        self.github.blueprint(20)
        self.github.ticket(21, 20)
        self.github.no_graphql = True
        self.assert_refused("could not say")
        self.assertNotIn("mason-bench", self.github.labels(20))

    def test_c24_he_is_told_once_however_often_the_gate_runs(self):
        self.github.blueprint(10, cap=None)
        self.gate()
        self.assert_refused()

    def test_c24_the_next_blueprint_that_may_start_is_not_held_up_by_it(self):
        self.github.blueprint(10, cap=None)
        self.github.blueprint(20)
        self.github.ticket(21, 20)
        self.assertEqual(self.gate(), {"start": "true", "blueprint": "#20"})
        self.assertIn("mason-bench", self.github.labels(10))
        self.assertEqual(self.github.bodies(20), [])

    def abroad(self, **more):
        self.github.issues = {}
        self.github.ticket(11, "faadiallop/bootcamp#5")
        self.github.ticket(12, "faadiallop/bootcamp#5")
        self.github.elsewhere["faadiallop/bootcamp#5"] = {"state": "open", "labels": [], **more}

    def test_c24_a_blueprint_in_another_repo_is_held_to_the_same(self):
        self.abroad(body="New cost: $0\nBuilding cap: $22")
        self.assertEqual(self.gate(), {"start": "true", "blueprint": "faadiallop/bootcamp#5"})
        self.github.edited(5, "stranger")
        self.assertEqual(self.gate()["start"], "false")

    def test_c24_and_its_first_ticket_here_alone_goes_on_the_bench(self):
        self.abroad(body="No number.")
        self.assert_refused("faadiallop/bootcamp#5", "Building cap: $8.00", number=11)
        self.assertNotIn("mason-bench", self.github.labels(12))

    def test_c24_the_log_says_what_was_benched_and_why(self):
        import io
        from contextlib import redirect_stderr
        self.github.blueprint(10, cap=None)
        said = io.StringIO()
        with redirect_stderr(said):
            self.gate()
        self.assertEqual(said.getvalue().count("\n"), 1)
        self.assertIn("benched #10", said.getvalue())
        self.assertIn("building cap", said.getvalue())


ACCEPTED = "$5 a month, accepted by the owner on Jan 3, 2027"
ITSELF = "You need do nothing"


class N1NewCost(Build):
    """The one thing that stops work to ask him: something he would have to pay for and does not pay for today."""

    def gate(self):
        self.assertEqual(self.run_script(G, payload={"sender": {"login": OWNER}}, HAS_TOKEN="true"), 0)
        return self.outputs()

    def assert_benched(self, *words):
        self.assertEqual(self.gate(), {"start": "false", "blueprint": ""})
        self.assertIn("mason-bench", self.github.labels(10))
        said, = self.github.bodies(10)
        for word in ("@" + OWNER, "take `mason-bench` off #10, last", *words):
            self.assertIn(word, said)
        self.assertNotIn("I recommend the line `Building cap", said)

    def test_n1_a_blueprint_that_would_cost_something_new_starts_no_lead_and_the_message_names_the_cost(self):
        self.github.blueprint(10, cost="$5 a month for a voice service")
        self.assert_benched("$5 a month for a voice service", "free parts", "tell Mason yes")
        self.assertNotIn(ITSELF, self.github.bodies(10)[0])

    def test_n1_the_message_does_not_give_an_agent_the_words_that_would_let_the_cost_pass(self):
        self.github.blueprint(10, cost="$5 a month for a voice service")
        self.gate()
        self.assertNotIn("accepted by the owner", self.github.bodies(10)[0])

    def test_n1_nor_does_one_that_does_not_say(self):
        self.github.blueprint(10, cost=None)
        self.assert_benched("`New cost: $0`", ITSELF)

    def test_n1_one_whose_cost_he_accepted_starts(self):
        self.github.blueprint(10, cost=ACCEPTED)
        self.assertEqual(self.gate(), {"start": "true", "blueprint": "#10"})

    def test_n21_a_build_that_brings_a_cost_he_accepted_tells_him_so_once_when_it_begins(self):
        self.github.blueprint(10, cost=ACCEPTED)
        for lead in (1, 2):
            self.assertEqual(self.run_script(B), 0)
            told = [b for b in self.github.bodies(10) if b.startswith("@" + OWNER)]
            self.assertEqual(len(told), 1, lead)
        self.assertIn(ACCEPTED, told[0])
        self.assertIn("take `mason-ready` off #10", told[0])

    def test_n21_one_that_brings_none_says_nothing(self):
        self.assertEqual(self.run_script(B), 0)
        self.assertEqual([b for b in self.github.bodies(10) if b.startswith("@")], [])

    def test_n1_the_next_blueprint_is_not_held_up_by_it(self):
        self.github.blueprint(10, cost="$5 a month")
        self.github.blueprint(20)
        self.github.ticket(21, 20)
        self.assertEqual(self.gate(), {"start": "true", "blueprint": "#20"})

    def test_n1_a_cost_written_in_after_the_gate_gives_the_lead_no_limit(self):
        self.github.blueprint(10, cost="$5 a month")
        self.assertEqual(self.run_script(B), 1)
        self.assertNotIn("limit", self.outputs())


class N4TheWeeksLimit(Build):

    def past(self, number, cost, days=1):
        began = (BEGAN - datetime.timedelta(days=days)).strftime(R.STAMP)
        record = {**R.new("400", 0, {}, False, 60, 59), "how": "by itself", "began": began, "ended": began, "minutes": 30,
                  "cost": cost, "next": 0}
        self.github.comment(number, R.body(record), WORKFLOW, began)

    def gate(self):
        import io
        from contextlib import redirect_stderr
        said = io.StringIO()
        with redirect_stderr(said):
            self.assertEqual(self.run_script(G, payload={"sender": {"login": OWNER}}, HAS_TOKEN="true"), 0)
        self.log = said.getvalue()
        return self.outputs()

    def setUp(self):
        super().setUp()
        self.github.blueprint(10, cap="$20")
        self.github.blueprint(5, state="closed")

    def test_n4_a_build_that_fits_in_what_the_week_has_left_starts(self):
        self.past(5, C.A_WEEK - 20)
        self.assertEqual(self.gate(), {"start": "true", "blueprint": "#10"})

    def test_n4_one_that_does_not_waits_and_nobody_is_asked(self):
        self.past(5, C.A_WEEK - 19)
        self.assertEqual(self.gate(), {"start": "false", "blueprint": ""})
        self.assertNotIn("mason-bench", self.github.labels(10))
        self.assertEqual(self.github.bodies(10), [])
        self.assertIn("#10 waits", self.log)
        self.assertIn("$%d" % C.A_WEEK, self.log)

    def test_n4_a_smaller_one_behind_it_that_fits_starts(self):
        self.past(5, C.A_WEEK - 19)
        self.github.blueprint(20, cap="$8")
        self.github.ticket(21, 20)
        self.assertEqual(self.gate(), {"start": "true", "blueprint": "#20"})

    def test_n4_one_whose_own_cap_is_over_the_limit_could_never_start_and_is_put_on_the_bench(self):
        self.github.blueprint(10, cap="$%d" % (C.A_WEEK + 1))
        self.assertEqual(self.gate(), {"start": "false", "blueprint": ""})
        self.assertIn("mason-bench", self.github.labels(10))
        said, = self.github.bodies(10)
        self.assertIn("$%d" % (C.A_WEEK + 1), said)
        self.assertIn("split", said)

    def test_n4_a_build_that_has_begun_goes_on_to_its_own_cap(self):
        self.past(5, C.A_WEEK)
        self.past(10, 3)
        self.assertEqual(self.gate(), {"start": "true", "blueprint": "#10"})

    def test_n4_what_was_used_more_than_seven_days_ago_no_longer_counts(self):
        self.past(5, C.A_WEEK, days=8)
        self.assertEqual(self.gate(), {"start": "true", "blueprint": "#10"})

    def test_n4_nor_does_it_where_its_record_was_changed_since(self):
        self.past(5, C.A_WEEK, days=8)
        self.github.comments[5][0]["updated_at"] = (BEGAN - datetime.timedelta(days=1)).strftime(R.STAMP)
        self.assertEqual(self.gate(), {"start": "true", "blueprint": "#10"})


class T230C33DraftIsWork(unittest.TestCase):

    HAND = {"sender": {"login": OWNER}}

    def starts(self, *pulls):
        return run("workflow_dispatch", self.HAND, IDLE, pulls)["start"]

    def pull(self, state="open", draft=True, head="faadiallop/x"):
        return {"number": 20, "state": state, "draft": draft, "head": {"ref": "mason/b10", "repo": head and {"full_name": head}},
                "base": {"repo": {"full_name": "faadiallop/x"}}}

    def test_c33_with_every_ticket_closed_an_open_draft_is_work(self):
        self.assertTrue(self.starts(self.pull()))

    def test_c33_one_that_is_ready_or_closed_is_not(self):
        self.assertFalse(self.starts(self.pull(draft=False)))
        self.assertFalse(self.starts(self.pull(state="closed")))
        self.assertFalse(self.starts(self.pull(state="closed", draft=False)))

    def test_c33_an_open_draft_beside_an_earlier_one_that_was_closed_is(self):
        self.assertTrue(self.starts(self.pull(state="closed", draft=False), self.pull()))

    def test_c33_an_open_draft_is_no_work_while_a_ticket_waits_on_him(self):
        issues = [*IDLE, ticket(12, 10, labels=["mason-bench"])]
        self.assertFalse(run("workflow_dispatch", self.HAND, issues, [self.pull()])["start"])

    def test_c33_a_strangers_branch_of_the_same_name_is_not_the_builds(self):
        for head in ("stranger/x", None):
            self.assertTrue(self.starts(self.pull(draft=False, head=head)))


class T230C29AGateThatHangs(unittest.TestCase):
    """GitHub calls a job `cancelled` at the job's own limit, as when a person cancels it, but `failure` at a step's limit,
    and the end job tells him of a gate that failed."""

    WORKFLOW = Path(__file__).resolve().parents[1] / "workflows" / "mason-build.yml"

    def test_c29_each_step_that_calls_github_ends_at_its_own_limit_before_the_jobs(self):
        gate = self.WORKFLOW.read_text().split("\n  gate:\n")[1].split("\n  build:\n")[0]
        job, *steps = gate.split("\n      - name: ")
        limit = re.compile(r"^ +timeout-minutes: (\d+)$", re.M)
        limits = [limit.search(s) for s in steps if "uses:" in s or "GH_TOKEN:" in s]
        self.assertEqual(len(limits), 2)
        self.assertTrue(all(limits), "a step that calls GitHub has no limit of its own")
        self.assertLess(sum(int(found.group(1)) for found in limits), int(limit.search(job).group(1)))


class T230C31AsksAgain(unittest.TestCase):
    """The one helper through which every script here asks GitHub, down to the program it runs."""

    COMMENT = ("-X", "POST", "repos/o/r/issues/10/comments", "-f", "body=the build is over\n")

    def ask(self, args, *answers):
        """Each answer is what `gh` prints, or its error; the last one is given for ever."""
        self.asked, self.waits, left = [], [], list(answers)

        def program(command, timeout=None, **_):
            self.limit = timeout
            self.asked.append(command[2:])
            answer = left.pop(0) if left[1:] else left[0]
            if isinstance(answer, Exception):
                raise answer
            return subprocess.CompletedProcess(command, 0, answer, "")
        with mock.patch.object(subprocess, "run", program), mock.patch("time.sleep", self.waits.append):
            return G.gh(*args)

    def error(self, said):
        return subprocess.CalledProcessError(1, "gh", stderr=said)

    PASSING = ("gh: Bad Gateway (HTTP 502)", "gh: HTTP 503", "gh: Too many requests (HTTP 429)",
               "gh: You have exceeded a secondary rate limit. Please wait a few minutes before you try again. (HTTP 403)",
               "gh: Something went wrong while executing your query.", 'Get "https://api.github.com/x": EOF',
               "error connecting to api.github.com\ncheck your internet connection or https://githubstatus.com")
    PLAIN = ("gh: Bad credentials (HTTP 401)", "gh: Resource not accessible by integration (HTTP 403)",
             "gh: Not Found (HTTP 404)", "gh: Validation Failed (HTTP 422)",
             "gh: Could not resolve to an Issue with the number of 9.")

    def test_c31_an_error_that_may_pass_is_asked_again_after_a_short_wait(self):
        for said in self.PASSING:
            with self.subTest(said=said):
                self.assertEqual(self.ask(["repos/o/r"], self.error(said), "{}"), "{}")
                self.assertEqual(len(self.asked), 2)
                self.assertLessEqual(self.waits[0], 5)

    def test_c31_a_call_that_hangs_is_ended_and_asked_again(self):
        self.assertEqual(self.ask(["repos/o/r"], subprocess.TimeoutExpired("gh", 60), "{}"), "{}")
        self.assertTrue(0 < (self.limit or 0) <= 60)

    def test_c31_it_gives_up_after_a_few_tries_and_pauses_for_less_than_half_a_minute_in_all(self):
        for error in (self.error(self.PASSING[0]), subprocess.TimeoutExpired("gh", 60)):
            with self.assertRaises(subprocess.CalledProcessError):
                self.ask(["repos/o/r"], error)
            self.assertIn(len(self.asked), range(3, 6))
            self.assertLess(sum(self.waits), 30)

    def test_c31_a_plain_refusal_is_not_asked_again(self):
        for said in self.PLAIN:
            with self.subTest(said=said), self.assertRaises(subprocess.CalledProcessError):
                self.ask(["repos/o/r"], self.error(said), "{}")
            self.assertEqual(len(self.asked), 1)

    def test_c31_a_start_is_asked_for_once_since_its_sender_tries_again_itself(self):
        with self.assertRaises(subprocess.CalledProcessError):
            self.ask(["-X", "POST", "repos/o/r/actions/workflows/mason.yml/dispatches", "-f", "ref=main"],
                     self.error(self.PASSING[0]))
        self.assertEqual(len(self.asked), 1)

    def test_c31_a_comment_whose_answer_was_lost_is_found_and_not_made_twice(self):
        made = {"id": 7, "body": "the build is over"}
        found = self.ask(self.COMMENT, self.error(self.PASSING[-1]), json.dumps([[{"id": 6, "body": "other"}, made]]))
        self.assertEqual(json.loads(found), made)
        self.assertEqual([a for a in self.asked if "POST" in a], [list(self.COMMENT)])

    def test_c31_only_a_comment_made_since_it_was_asked_for_is_taken_for_it(self):
        with mock.patch("time.time", lambda: 1798106400):
            self.ask(self.COMMENT, self.error(self.PASSING[0]), "[[]]", '{"id": 8}')
        self.assertIn("repos/o/r/issues/10/comments?since=2026-12-24T09:59:00Z&per_page=100", self.asked[1])
        self.assertEqual(self.asked[2], list(self.COMMENT))

    def test_c31_what_was_taken_off_though_the_answer_was_lost_counts_as_taken_off(self):
        off = ("-X", "DELETE", "repos/o/r/issues/11/labels/mason-building")
        self.assertEqual(self.ask(off, self.error(self.PASSING[-1]), self.error(self.PLAIN[2])), "")
        with self.assertRaises(subprocess.CalledProcessError):
            self.ask(off, self.error(self.PLAIN[2]))


if __name__ == "__main__":
    unittest.main()
