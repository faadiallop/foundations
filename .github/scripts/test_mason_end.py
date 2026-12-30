import datetime
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mason_begin as B  # noqa: E402
import mason_end as E  # noqa: E402
import mason_gate as G  # noqa: E402
import mason_message as M  # noqa: E402
import mason_record as R  # noqa: E402
import mason_stop as S  # noqa: E402
from fake_github import Build, LEAD, OWNER as PERSON, Shaky, WORKFLOW  # noqa: E402

OWNER = "faadiallop"
REPO = "faadiallop/foundations"


class Fakes:

    def __init__(self, refuse=0):
        self.refuse = refuse
        self.sent, self.comments, self.waits = [], [], []

    def send(self, target, closed):
        self.sent.append((target, closed))
        if self.refuse:
            self.refuse -= 1
            raise RuntimeError("refused")

    def comment(self, number, body):
        self.comments.append((number, body))

    def sleep(self, seconds):
        self.waits.append(seconds)

    def finish(self, closed=(), ready=None, token=True):
        return E.finish(REPO, OWNER, list(closed), ready, token, self.send, self.comment, self.sleep)


def closed(number, waiters=(), blueprint=None):
    return {"number": number, "blueprint": blueprint or 10, "waiters": list(waiters)}


class C12Start(unittest.TestCase):

    def test_c12_more_work_ready_starts_the_workflow_again_in_the_same_repo(self):
        f = Fakes()
        f.finish(ready=30)
        self.assertEqual(f.sent, [(REPO, None)])
        self.assertEqual(f.comments, [])

    def test_c12_no_work_ready_starts_nothing(self):
        f = Fakes()
        f.finish(closed=[closed(11)], ready=None)
        self.assertEqual(f.sent, [])
        self.assertEqual(f.comments, [])

    def test_c12_each_waiting_repo_gets_a_signal_naming_the_issue_that_closed(self):
        f = Fakes()
        f.finish(closed=[closed(11, ["faadiallop/other#7", "faadiallop/third#2"]), closed(12, ["faadiallop/other#9"])])
        self.assertEqual(f.sent, [("faadiallop/other", REPO + "#11"),
                                  ("faadiallop/third", REPO + "#11"),
                                  ("faadiallop/other", REPO + "#12")])

    def test_c12_a_closed_issue_nobody_waits_on_sends_no_signal(self):
        f = Fakes()
        f.finish(closed=[closed(11)])
        self.assertEqual(f.sent, [])

    def test_c12_without_the_start_token_no_signal_is_sent(self):
        f = Fakes()
        f.finish(closed=[closed(11, ["faadiallop/other#7"])], token=False)
        self.assertEqual(f.sent, [])

    def test_c12_without_the_start_token_each_such_issue_says_so_and_names_the_owner(self):
        f = Fakes()
        f.finish(closed=[closed(11, ["faadiallop/other#7"]), closed(12), closed(13, ["faadiallop/third#2"])], token=False)
        self.assertEqual([n for n, _ in f.comments], [11, 13])
        for _, body in f.comments:
            self.assertIn("@" + OWNER, body)
            self.assertIn("MASON_START_TOKEN", body)
            self.assertIn("not started", body)
        self.assertIn("faadiallop/other", f.comments[0][1])

    def test_c12_without_the_start_token_the_step_passes(self):
        self.assertEqual(Fakes().finish(closed=[closed(11, ["faadiallop/other#7"])], token=False), 0)

    def test_c12_a_start_github_refuses_is_tried_three_times(self):
        f = Fakes(refuse=2)
        f.finish(ready=30)
        self.assertEqual(len(f.sent), 3)
        self.assertEqual(f.comments, [])

    def test_c12_a_start_that_fails_three_times_is_said_on_the_blueprint_and_names_the_owner(self):
        f = Fakes(refuse=99)
        f.finish(ready=30)
        self.assertEqual(len(f.sent), 3)
        self.assertEqual([n for n, _ in f.comments], [30])
        self.assertIn("@" + OWNER, f.comments[0][1])
        self.assertIn("next build was not started", f.comments[0][1])

    def test_c12_a_signal_that_fails_three_times_is_said_on_the_blueprint_of_the_closed_ticket(self):
        f = Fakes(refuse=99)
        f.finish(closed=[closed(11, ["faadiallop/other#7"], blueprint=10)])
        self.assertEqual(len(f.sent), 3)
        self.assertEqual([n for n, _ in f.comments], [10])
        self.assertIn("@" + OWNER, f.comments[0][1])
        self.assertIn("not started", f.comments[0][1])

    def test_c12_one_failed_signal_does_not_stop_the_others(self):
        f = Fakes(refuse=3)
        f.finish(closed=[closed(11, ["faadiallop/other#7", "faadiallop/third#2"])], ready=30)
        self.assertEqual([t for t, _ in f.sent],
                         ["faadiallop/other"] * 3 + ["faadiallop/third", REPO])
        self.assertEqual(len(f.comments), 1)

    def test_c12_the_step_passes_though_a_start_failed(self):
        self.assertEqual(Fakes(refuse=99).finish(ready=30), 0)

    def test_c12_without_the_start_token_the_next_build_is_said_not_started_on_the_blueprint(self):
        f = Fakes()
        f.finish(ready=30, token=False)
        self.assertEqual(f.sent, [])
        self.assertEqual([n for n, _ in f.comments], [30])
        self.assertIn("@" + OWNER, f.comments[0][1])


class C12Dispatch(unittest.TestCase):

    def calls(self, branch="next", closed=None, fail_read=False, fail_post=False):
        seen = []

        def call(*args):
            seen.append(args)
            if args[0] == "repos/faadiallop/other":
                if fail_read:
                    raise RuntimeError("cannot read")
                return json.dumps({"default_branch": branch})
            if fail_post:
                raise RuntimeError("refused")
            return ""
        return seen, call

    def test_c12_the_default_branch_is_read_from_the_target_and_not_assumed(self):
        seen, call = self.calls(branch="next")
        E.dispatch("faadiallop/other", None, call)
        post = seen[-1]
        self.assertIn("repos/faadiallop/other/actions/workflows/mason.yml/dispatches", post)
        self.assertIn("ref=next", post)

    def test_c12_a_start_signal_carries_the_closed_issue_as_an_input(self):
        seen, call = self.calls()
        E.dispatch("faadiallop/other", "faadiallop/foundations#11", call)
        self.assertIn("inputs[closed]=faadiallop/foundations#11", seen[-1])

    def test_c12_the_restart_in_the_same_repo_carries_no_input(self):
        seen, call = self.calls()
        E.dispatch("faadiallop/other", None, call)
        self.assertFalse([a for a in seen[-1] if "inputs" in a])

    def test_c12_a_start_is_a_workflow_dispatch_never_a_repository_dispatch(self):
        seen, call = self.calls()
        E.dispatch("faadiallop/other", "faadiallop/foundations#11", call)
        self.assertFalse([a for call_ in seen for a in call_ if a.endswith("/dispatches") and "/actions/" not in a])

    def test_c12_a_default_branch_that_cannot_be_read_is_a_refused_start(self):
        seen, call = self.calls(fail_read=True)
        with self.assertRaises(Exception):
            E.dispatch("faadiallop/other", None, call)
        self.assertEqual(len(seen), 1)

    def test_c12_a_dispatch_github_refuses_is_a_refused_start(self):
        seen, call = self.calls(fail_post=True)
        with self.assertRaises(Exception):
            E.dispatch("faadiallop/other", None, call)


class FakeGitHub:

    def __init__(self, tickets, blueprint):
        self.tickets, self.blueprint = tickets, blueprint
        self.posts = []

    def __call__(self, *args, token=None):
        path = [a for a in args if a.startswith("repos/")][0]
        if "-X" in args:
            self.posts.append(path)
            return ""
        if path.startswith("repos/%s/issues?" % REPO):
            return json.dumps([self.tickets])
        if path.startswith("repos/%s/pulls?" % REPO):
            return json.dumps([[]])
        if path == "repos/faadiallop/bootcamp/issues/5":
            if self.blueprint is None:
                raise subprocess.CalledProcessError(1, "gh")
            return json.dumps(self.blueprint)
        if path == "repos/" + REPO:
            return json.dumps({"default_branch": "main"})
        raise AssertionError("unexpected call " + path)


def waiting_ticket():
    return {"number": 11, "state": "open", "labels": [{"name": "mason-ticket"}],
            "body": "Blueprint: faadiallop/bootcamp#5\n\n## What to build\nx\n\n## Blocked by\n\nnone\n"}


class C12WorkInAnotherRepo(unittest.TestCase):

    def end(self, blueprint):
        fake = FakeGitHub([waiting_ticket()], blueprint)
        env = {"REPO": REPO, "OWNER": OWNER, "SINCE": "", "GITHUB_RUN_ID": "501", "MASON_START_TOKEN": "token"}
        with mock.patch.dict(os.environ, env), mock.patch.object(E, "gh", fake), \
                mock.patch.object(E.G, "gh", fake):
            self.assertEqual(E.main(), 0)
        return fake

    START = "repos/%s/actions/workflows/mason.yml/dispatches" % REPO

    def test_c12_a_ticket_whose_blueprint_is_open_in_another_repo_starts_the_workflow_again_here(self):
        self.assertEqual(self.end({"state": "open", "labels": []}).posts, [self.START])

    def test_c12_a_ticket_whose_blueprint_is_closed_in_another_repo_starts_nothing(self):
        self.assertEqual(self.end({"state": "closed", "labels": []}).posts, [])

    def test_c12_a_ticket_whose_blueprint_is_on_the_bench_in_another_repo_starts_nothing(self):
        self.assertEqual(self.end({"state": "open", "labels": [{"name": "mason-bench"}]}).posts, [])

    def test_c12_a_ticket_whose_blueprint_cannot_be_read_starts_nothing(self):
        self.assertEqual(self.end(None).posts, [])


class C12Reading(unittest.TestCase):

    def test_c12_waited_on_by_lines_name_the_waiting_issues(self):
        comments = ["Waited on by: faadiallop/other#7", "unrelated", "Waited on by: faadiallop/third#2\n"]
        self.assertEqual(E.waiters(comments), ["faadiallop/other#7", "faadiallop/third#2"])

    def test_c12_a_line_that_only_mentions_the_words_names_nobody(self):
        self.assertEqual(E.waiters(["He said Waited on by: nobody", "Waited on by: #7"]), [])


class C2SaysWhatItSent(unittest.TestCase):
    def run_finish(self, f, **kw):
        lines = []
        E.finish(REPO, OWNER, list(kw.get("closed", ())), kw.get("ready"), kw.get("token", True),
                 f.send, f.comment, f.sleep, say=lines.append)
        return lines

    def test_c2_a_start_sent_names_the_repo_and_the_closed_issue(self):
        lines = self.run_finish(Fakes(), closed=[closed(11, ["faadiallop/other#7"])])
        self.assertEqual(len(lines), 1)
        self.assertIn("faadiallop/other", lines[0])
        self.assertIn("%s#11" % REPO, lines[0])

    def test_c2_the_restart_names_the_repo_and_no_issue(self):
        lines = self.run_finish(Fakes(), ready=30)
        self.assertEqual(len(lines), 1)
        self.assertIn(REPO, lines[0])
        self.assertIn("no closed issue", lines[0])

    def test_c2_a_refused_start_says_githubs_message_once_the_start_is_given_up(self):
        f = Fakes(refuse=99)
        f.send = lambda target, closed: (_ for _ in ()).throw(RuntimeError("Workflow does not have 'workflow_dispatch' trigger"))
        lines = self.run_finish(f, ready=30)
        self.assertEqual(len(lines), 1)
        self.assertIn("refused", lines[0])
        self.assertIn("Workflow does not have 'workflow_dispatch' trigger", lines[0])

    def test_c2_a_start_that_goes_through_on_a_retry_is_said_sent(self):
        lines = self.run_finish(Fakes(refuse=1), ready=30)
        self.assertEqual(len(lines), 1)
        self.assertIn("sent", lines[0])

    def test_c2_nothing_to_send_says_why(self):
        lines = self.run_finish(Fakes(), closed=[closed(11)])
        self.assertEqual(len(lines), 1)
        self.assertIn("sent nothing", lines[0])

    def test_c2_no_token_says_why_for_each_start_it_could_not_send(self):
        lines = self.run_finish(Fakes(), closed=[closed(11, ["faadiallop/other#7"])], ready=30, token=False)
        self.assertEqual(len(lines), 2)
        for line in lines:
            self.assertIn("sent nothing", line)
            self.assertIn("MASON_START_TOKEN", line)

    def test_c3_no_line_holds_the_token_though_githubs_message_does(self):
        secret = "ghp_SECRETVALUE123"
        err = subprocess.CalledProcessError(1, ["gh", "api"], stderr="Bad credentials for %s" % secret)

        def refuse(*args, token=None):
            raise err
        import io
        from contextlib import redirect_stderr, redirect_stdout
        buf = io.StringIO()
        env = {"REPO": REPO, "OWNER": OWNER, "SINCE": "", "GITHUB_RUN_ID": "501", "MASON_START_TOKEN": secret}
        fake = FakeGitHub([waiting_ticket()], {"state": "open", "labels": []})
        real = fake.__call__

        def gh(*args, token=None):
            if "-X" in args and "dispatches" in " ".join(args):
                refuse()
            return real(*args, token=token)
        with mock.patch.dict(os.environ, env), mock.patch.object(E, "gh", gh), \
                mock.patch.object(E.G, "gh", gh), mock.patch.object(E.time, "sleep"), \
                redirect_stderr(buf), redirect_stdout(buf):
            E.main()
        self.assertIn("refused", buf.getvalue())
        self.assertIn("Bad credentials", buf.getvalue())
        self.assertNotIn(secret, buf.getvalue())


class Run(Build):

    def setUp(self):
        super().setUp()
        self.runs = 0

    def stamp(self, minutes):
        return "2026-12-24T%02d:%02d:00Z" % (10 + minutes // 60, minutes % 60)

    def end(self, minutes=30, **env):
        with mock.patch.object(E, "gh", self.github), mock.patch.object(E.time, "sleep"):
            return self.run_script(E, minutes=minutes, **{"SINCE": self.stamp(0), "MASON_START_TOKEN": "token",
                                                          "GATE": "success", "BUILD": "success", "LEAD": "", **env})

    def lead(self, work=lambda at: None, outcome="success", status="success", event="workflow_dispatch",
             payload=None, blueprint="#10", **env):
        start = 60 * self.runs
        self.runs += 1
        (self.temp / "claude-execution-output.json").unlink(missing_ok=True)
        env.update(GITHUB_RUN_ID=str(500 + self.runs), BLUEPRINT=blueprint)
        self.run_script(B, minutes=start, event=event, payload=payload, **env)
        self.given = self.outputs().get("limit")
        if not self.given:
            outcome = "skipped"
        if outcome != "skipped":
            work(self.stamp(start + 10))
        self.run_script(S, minutes=start + 20, LEAD=outcome, STATUS=status, **env)
        self.end(minutes=start + 21, SINCE=self.stamp(start), BUILD=status, LEAD=outcome,
                 SIGNAL=((payload or {}).get("inputs") or {}).get("closed", ""), **env)

    def lose(self, work=lambda at: None, blueprint="#10", minutes=15, **more):
        """A lead whose machine is lost: nothing after it runs there, and the build job passes nothing on."""
        start = 60 * self.runs
        self.runs += 1
        run = str(500 + self.runs)
        self.run_script(B, minutes=start, GITHUB_RUN_ID=run, BLUEPRINT=blueprint)
        work(self.stamp(start + 10))
        self.end(minutes=start + minutes, **{"SINCE": self.stamp(start), "BUILD": "failure", "GITHUB_RUN_ID": run,
                                             "BLUEPRINT": blueprint, **more})

    def close(self, number, reason=None):
        def work(at):
            self.github.issues[number].update(state="closed", closed_at=at, state_reason=reason)
        return work

    def records(self):
        return R.read(self.github.comments.get(10, []))

    def past(self, run="400", who=WORKFLOW, **more):
        record = {**R.new(run, 0, {}, False, 60, 59), "how": "by itself", "ended": "2026-12-24T09:30:00Z", "minutes": 30,
                  "began": "2026-12-24T09:00:00Z", "next": 1, **more}
        self.github.comment(10, R.body(record), who)

    def starts(self):
        return len(self.github.starts)

    def benched(self):
        return "mason-bench" in self.github.labels(10)


class T228C12Restarts(Run):

    def setUp(self):
        super().setUp()
        for number in range(12, 20):
            self.github.ticket(number)

    def test_c12_a_lead_that_ended_with_work_ready_is_started_again(self):
        self.lead(self.close(11))
        self.assertEqual(self.github.starts, [(REPO, None)])
        self.assertFalse(self.benched())
        self.assertEqual(self.records()[0]["next"], 1)
        self.assertIn("restart 1 of 3", self.github.bodies(10)[0].split("<!--")[0])

    def test_t227_c8_a_lead_stopped_as_its_sign_in_ran_out_ended_early_and_is_started_again(self):
        self.lead(self.close(11), outcome="failure", status="failure")
        self.assertEqual((self.records()[0]["how"], self.records()[0]["next"], self.starts()), ("error", 1, 1))

    def test_c12_there_are_three_restarts_and_no_fourth(self):
        for number in range(11, 14):
            self.lead(self.close(number))
        self.assertEqual(self.starts(), 3)
        self.lead(self.close(14))
        self.assertEqual(self.starts(), 3)
        self.assertEqual([r["restart"] for r in self.records()], [0, 1, 2, 3])
        self.assertEqual([r["next"] for r in self.records()], [1, 2, 3, 0])

    def test_c12_a_build_whose_work_is_done_is_not_started_again(self):
        self.github.issues = {n: i for n, i in self.github.issues.items() if n in (10, 11)}

        def work(at):
            self.close(11)(at)
            self.github.pull("mason/b10")
        self.lead(work)
        self.assertEqual(self.starts(), 0)

    def test_c12_a_ticket_that_only_the_start_signal_made_ready_is_started_again_with_that_signal(self):
        self.github.issues = {10: self.github.issues[10]}
        self.github.ticket(11, blockers="- faadiallop/private#7")
        self.github.elsewhere["faadiallop/private#7"] = None
        self.lead(payload={"inputs": {"closed": "faadiallop/private#7"}})
        self.assertEqual(self.github.starts, [(REPO, "faadiallop/private#7")])


class T228C13StartedAnew(Run):

    OWN = {"event": "issues", "payload": {"action": "unlabeled", "label": {"name": "mason-bench"}, "issue": {"number": 10}}}

    def setUp(self):
        super().setUp()
        for number in range(12, 20):
            self.github.ticket(number)

    def test_c13_a_build_that_is_over_and_started_again_has_three_restarts_anew(self):
        for number in range(11, 15):
            self.lead(self.close(number))
        self.assertEqual(self.starts(), 3)
        self.github.blueprint(10)
        for number in range(15, 19):
            self.lead(self.close(number))
        self.assertEqual([r["restart"] for r in self.records()], [0, 1, 2, 3] * 2)
        self.assertEqual(self.starts(), 6)

    def test_c13_his_own_label_on_the_blueprint_is_a_new_build_though_the_restart_sent_never_began(self):
        self.lead(self.close(11))
        self.assertEqual(self.records()[-1]["next"], 1)
        self.lead(self.close(12), **self.OWN)
        self.assertEqual(self.records()[-1]["restart"], 0)

    def test_c13_a_label_on_another_issue_is_no_new_build_of_this_one(self):
        self.lead(self.close(11))
        self.lead(self.close(12), event="issues", payload={"action": "labeled", "issue": {"number": 20}})
        self.assertEqual(self.records()[-1]["restart"], 1)

    def test_c13_a_lead_that_nothing_has_yet_judged_is_followed_by_a_restart_and_not_by_a_new_build(self):
        self.run_script(B, GITHUB_RUN_ID="400")
        self.lead(self.close(11))
        self.assertEqual(self.records()[-1]["restart"], 1)


class T228C14NothingNew(Run):

    def second(self, work=lambda at: None, **more):
        self.github.ticket(12)
        self.lead()
        self.assertEqual(self.starts(), 1)
        self.lead(work, **more)

    def test_c14_a_restart_that_finished_nothing_is_not_followed_by_another(self):
        self.second()
        self.assertEqual(self.starts(), 1)
        self.assertEqual([r["next"] for r in self.records()], [1, 0])

    def test_c14_a_restart_that_closed_a_ticket_is(self):
        self.second(self.close(11))
        self.assertEqual(self.starts(), 2)

    def test_c14_a_restart_that_saved_a_new_commit_on_a_ticket_is(self):
        self.github.refs = {"mason/b10": "base"}
        self.second(lambda at: self.github.refs.update({"mason/t11": "new"}))
        self.assertEqual(self.starts(), 2)

    def test_c14_a_restart_that_commented_a_finished_review_is(self):
        self.second(lambda at: self.github.comment(10, "Review 1, 2026-12-24: one finding to mend.", LEAD, at))
        self.assertEqual(self.starts(), 2)

    def test_c14_a_restart_that_marked_the_pull_request_ready_is(self):
        self.github.pull("mason/b10", draft=True)
        self.second(lambda at: self.github.pulls[0].update(draft=False))
        self.assertEqual(self.starts(), 2)

    def test_c14_a_ticket_he_dropped_meanwhile_is_not_the_leads_doing(self):
        self.second(self.close(11, "not_planned"))
        self.assertEqual(self.starts(), 1)

    def test_c14_a_restart_that_died_before_its_agent_ran_finished_nothing(self):
        self.lead(outcome="skipped", status="failure")
        self.lead(outcome="skipped", status="failure")
        self.assertEqual(self.starts(), 1)

    def test_c14_a_run_that_died_before_its_record_was_begun_is_counted_too(self):
        for run in ("501", "502"):
            self.end(GITHUB_RUN_ID=run, BUILD="failure")
        self.assertEqual(self.starts(), 1)
        self.assertEqual([(r["run"], r["how"]) for r in self.records()], [("501", "error"), ("502", "error")])


class T228C15WaitsOnHim(Run):

    def ended(self, setup):
        self.lead(lambda at: setup())
        return self.starts()

    def test_c15_a_ticket_put_on_the_bench_causes_no_restart(self):
        self.assertEqual(self.ended(lambda: self.github.ticket(11, labels=["mason-bench"])), 0)

    def test_c15_a_blueprint_put_on_the_bench_causes_no_restart(self):
        self.assertEqual(self.ended(lambda: self.github.blueprint(10, ["mason-bench"])), 0)

    def test_c15_a_ticket_whose_blocker_is_open_causes_no_restart(self):
        def setup():
            self.github.ticket(11, labels=["mason-bench"])
            self.github.ticket(12, blockers="- #11")
            self.github.ticket(13, blockers="- faadiallop/other#7")
            self.github.elsewhere["faadiallop/other#7"] = {"state": "open"}
        self.assertEqual(self.ended(setup), 0)

    def test_c15_a_pull_request_marked_ready_causes_no_restart(self):
        def setup():
            self.close(11)(self.stamp(5))
            self.github.pull("mason/b10")
        self.assertEqual(self.ended(setup), 0)

    def test_c15_a_ready_ticket_beside_one_that_waits_on_him_still_does(self):
        def setup():
            self.github.ticket(11, labels=["mason-bench"])
            self.github.ticket(12)
        self.assertEqual(self.ended(setup), 1)


class T230C33CarriesOn(Run):

    def test_c33_a_lead_that_ends_before_the_review_or_during_the_checks_is_followed_by_one_that_carries_on(self):
        self.github.pull("mason/b10", draft=True)
        self.lead(self.close(11))
        self.assertEqual(self.starts(), 1)
        self.lead(lambda at: self.github.comment(10, "Review 1, 2026-12-24: no findings.", LEAD, at))
        self.assertEqual(self.starts(), 2)
        self.lead(lambda at: self.github.pulls[0].update(draft=False))
        self.assertEqual(self.starts(), 2)
        self.assertFalse(self.benched())


class T228C16Cancelled(Run):

    def test_c16_a_build_cancelled_while_its_lead_is_at_work_goes_on_the_bench_and_is_not_restarted(self):
        self.github.ticket(12)
        self.lead(self.close(11), outcome="cancelled", status="cancelled")
        self.assertEqual(self.starts(), 0)
        self.assertTrue(self.benched())
        self.assertEqual(self.records()[0]["how"], "cancelled")
        self.assertIn("@" + OWNER, self.github.bodies(10)[-1])
        self.assertIn("cancelled", self.github.bodies(10)[-1])

    def test_c16_so_does_one_cancelled_as_its_time_runs_out(self):
        for outcome in ("cancelled", "failure"):
            with self.subTest(outcome=outcome):
                self.setUp()
                self.lead(outcome=outcome, status="cancelled", LEAD_MINUTES="20")
                self.assertEqual((self.starts(), self.benched()), (0, True))

    def test_c16_it_goes_on_the_bench_though_all_that_is_left_waits(self):
        self.lead(lambda at: self.github.ticket(11, labels=["mason-bench"]), outcome="cancelled", status="cancelled")
        self.assertTrue(self.benched())

    def test_c16_a_blueprint_that_was_closed_or_benched_already_is_left_as_it_is(self):
        self.lead(lambda at: self.github.blueprint(10, state="closed"), outcome="cancelled", status="cancelled")
        self.assertFalse(self.benched())
        self.github.blueprint(10)
        self.lead(lambda at: self.github.blueprint(10, ["mason-bench"]), outcome="cancelled", status="cancelled")
        self.assertNotIn(("POST", "repos/%s/issues/10/labels" % REPO), self.github.writes)

    def test_c16_a_run_cancelled_before_its_lead_began_benches_nothing_posts_nothing_and_starts_nothing(self):
        self.github.blueprint(20)
        self.github.ticket(21, 20)
        self.lead(outcome="skipped", status="cancelled")
        self.assertEqual(self.github.comments.get(10, []), [])
        self.assertEqual(self.github.labels(10), {"mason-blueprint"})
        self.assertEqual(self.starts(), 0)

    def test_c16_nor_does_a_run_cancelled_before_it_chose_its_work(self):
        for outcome in ("", "skipped"):
            self.end(LEAD=outcome, BUILD="cancelled")
        self.assertEqual((self.github.comments, self.github.starts), ({}, []))
        self.assertFalse(self.benched())

    def test_c16_a_restart_cancelled_before_its_lead_began_leaves_the_count_as_it_was(self):
        self.lead()
        self.lead(outcome="skipped", status="cancelled")
        self.lead()
        self.assertEqual([r["restart"] for r in self.records()], [0, 1])


class T228C18BenchOrLeave(Run):

    def assert_benched_saying(self, *words):
        self.assertTrue(self.benched())
        said = [b for b in self.github.bodies(10) if "mason-lead:" not in b]
        self.assertEqual(len(said), 1)
        for word in ("@" + OWNER, *words):
            self.assertIn(word, said[0])
        self.assertEqual(self.records()[-1]["next"], 0)

    def test_c18_after_the_third_restart_ends_with_work_left_the_blueprint_goes_on_the_bench(self):
        for number in range(12, 20):
            self.github.ticket(number)
        for number in range(11, 15):
            self.assertFalse(self.benched())
            self.lead(self.close(number))
        self.assert_benched_saying("third restart")

    def test_c18_a_lead_that_ends_at_once_with_nothing_done_is_started_again_once_and_then_benched(self):
        waiting = 1
        while waiting and self.runs < 9:
            before = self.starts()
            if G.has_work(10, list(self.github.issues.values()), self.github.pulls):
                self.lead()
            waiting += self.starts() - before - 1
        self.assertEqual(self.runs, 2)
        self.assert_benched_saying("finished nothing new")

    def test_c18_so_is_one_that_dies_each_time_before_its_record_is_begun(self):
        for run in ("501", "502", "503"):
            self.end(GITHUB_RUN_ID=run, BUILD="failure")
        self.assertEqual(self.starts(), 1)
        self.assert_benched_saying("failed before its lead began")

    def test_c18_a_restart_that_cannot_be_sent_for_want_of_the_token_benches_the_blueprint(self):
        self.lead(MASON_START_TOKEN="")
        self.assertEqual(self.starts(), 0)
        self.assert_benched_saying("MASON_START_TOKEN")

    def test_c18_a_restart_that_github_refuses_benches_the_blueprint(self):
        self.github.refuse_starts = True
        self.lead()
        self.assert_benched_saying("refused")

    def test_c18_when_all_that_is_left_waits_the_blueprint_is_not_benched(self):
        def work(at):
            self.github.ticket(11, labels=["mason-bench"])
            self.github.ticket(12, blockers="- #11")
        for _ in range(2):
            self.lead(work)
        self.assertFalse(self.benched())
        self.assertEqual(len(self.github.bodies(10)), 2 * len(self.records()))
        self.assertIn("waits for your answer on #11", self.github.bodies(10)[-1])
        self.assertEqual(self.starts(), 0)

    def test_c18_a_blueprint_that_another_run_has_taken_up_gets_no_start_and_no_bench(self):
        self.run_script(B)
        self.run_script(S, minutes=20, LEAD="success", STATUS="success")
        self.run_script(B, minutes=21, GITHUB_RUN_ID="502")
        self.end(minutes=22)
        self.assertEqual(self.starts(), 0)
        self.assertFalse(self.benched())
        self.assertEqual([r["next"] for r in self.records()], [0, None])

    def test_c18_the_end_job_run_again_sends_no_second_start(self):
        self.github.ticket(12)
        self.lead(self.close(11))
        self.end(minutes=30)
        self.assertEqual(self.github.starts, [(REPO, None)])
        self.assertEqual(self.records()[0]["next"], 1)

    def test_c18_nor_one_for_the_next_blueprint_or_another_repository_once_the_message_is_sent(self):
        self.github.blueprint(20)
        self.github.ticket(21, 20)

        def work(at):
            self.close(11)(at)
            self.github.comment(11, "Waited on by: faadiallop/other#7")
        self.lead(work, outcome="cancelled", status="cancelled")
        sent = list(self.github.starts)
        self.assertEqual(sent, [("faadiallop/other", REPO + "#11"), (REPO, None)])
        self.end(minutes=30)
        self.assertEqual(self.github.starts, sent)

    def test_c18_the_next_blueprint_is_started_when_this_one_goes_on_the_bench_or_waits(self):
        self.github.blueprint(20)
        self.github.ticket(21, 20)
        self.lead(outcome="cancelled", status="cancelled")
        self.assertEqual(self.starts(), 1)
        self.github.blueprint(10)
        self.lead(lambda at: self.github.ticket(11, labels=["mason-bench"]))
        self.assertEqual(self.starts(), 2)

    def test_c18_a_restart_is_the_one_start_sent_here(self):
        self.github.blueprint(20)
        self.github.ticket(21, 20)
        self.lead()
        self.assertEqual(self.starts(), 1)


class T228AnotherReposBlueprint(Run):

    def setUp(self):
        super().setUp()
        self.github.issues = {}
        self.github.elsewhere["faadiallop/bootcamp#5"] = {"state": "open", "labels": [], "body": "New cost: $0\nBuilding cap: $60"}
        for number in (11, 12):
            self.github.ticket(number, "faadiallop/bootcamp#5")

    def run_abroad(self, work=lambda at: None, **more):
        self.lead(work, blueprint="faadiallop/bootcamp#5", **more)

    def test_c12_a_lead_that_closed_a_ticket_of_it_is_followed_by_another(self):
        self.run_abroad(self.close(11))
        self.assertEqual(self.starts(), 1)
        self.assertEqual(self.github.comments.get(12, []), [])

    def test_c18_a_lead_that_closed_none_is_not_and_its_ticket_here_goes_on_the_bench(self):
        self.run_abroad()
        self.assertEqual(self.starts(), 0)
        self.assertIn("mason-bench", self.github.labels(11))
        self.assertIn("@" + OWNER, self.github.bodies(11)[0])

    def test_c18_another_blueprint_is_still_started_then(self):
        self.github.elsewhere["faadiallop/other#3"] = {"state": "open", "labels": []}
        self.github.ticket(13, "faadiallop/other#3")
        self.run_abroad()
        self.assertEqual(self.starts(), 1)
        self.assertNotIn("mason-bench", self.github.labels(12))

    def lost(self, **more):
        self.github.ticket(12, "faadiallop/bootcamp#5", labels=["mason-building"])
        self.github.blueprint(20)
        self.github.ticket(21, 20, labels=["mason-building"])
        self.end(BUILD="failure", BLUEPRINT="faadiallop/bootcamp#5", **more)
        self.assertIn("mason-building", self.github.labels(21))

    def test_c31_when_its_machine_is_lost_its_ticket_here_goes_back_and_no_other_builds(self):
        self.lost()
        self.assertNotIn("mason-building", self.github.labels(12))
        self.assertIn("mason-bench", self.github.labels(11))

    def test_c31_where_its_own_machine_put_its_tickets_back_one_marked_since_is_left_alone(self):
        self.lost(LEAD="failure")
        self.assertIn("mason-building", self.github.labels(12))

    def test_c16_nor_is_one_that_was_cancelled(self):
        self.run_abroad(self.close(11), outcome="cancelled", status="cancelled")
        self.assertEqual(self.starts(), 0)
        self.assertIn("mason-bench", self.github.labels(12))


class T228C21OnlyTheWorkflowsRecords(Run):

    def forged(self, run="999", **more):
        with mock.patch.object(R, "now", lambda: datetime.datetime(2026, 12, 24, 9, tzinfo=datetime.timezone.utc)):
            return R.body({**R.new(run, 0, {}, False), "how": "by itself", "ended": "x", "minutes": 1, **more})

    def test_c21_a_record_that_the_lead_or_a_person_wrote_changes_no_count(self):
        self.github.ticket(12)
        for who in (LEAD, PERSON):
            self.github.comment(10, self.forged(restart=3, next=3), who)
        self.lead(self.close(11))
        self.assertEqual(self.records()[-1]["restart"], 0)
        self.assertEqual(self.starts(), 1)

    def test_c21_nor_does_one_they_write_while_the_lead_works(self):
        self.github.ticket(12)

        def work(at):
            self.close(11)(at)
            self.github.comment(10, self.forged("501", restart=3), LEAD)
            self.github.comment(10, self.forged("502", restart=0), PERSON)
        self.lead(work)
        self.assertEqual(self.starts(), 1)
        self.assertEqual(self.records()[0]["next"], 1)

    def test_c21_a_record_quoted_inside_a_comment_of_the_workflows_own_counts_for_nothing(self):
        self.github.comment(10, "> " + self.forged(restart=3, next=3).replace("\n", "\n> "), WORKFLOW)
        self.lead()
        self.assertEqual(self.records()[-1]["restart"], 0)


class T228C20LostMachine(Run):

    def test_c20_a_lead_whose_record_nothing_filled_in_lost_its_machine(self):
        self.github.ticket(12)
        self.run_script(B)
        self.close(11)(self.stamp(5))
        self.end(minutes=25)
        record = self.records()[0]
        self.assertEqual((record["how"], record["minutes"], record["cost"], record["finished"]["closed"], record["next"]),
                         ("machine lost", 25, None, [11], 1))
        self.assertIn("its machine was lost", self.github.bodies(10)[0])

    def test_c12_a_ticket_the_stop_script_could_not_put_back_is_put_back_and_started_again(self):
        self.github.ticket(11, labels=["mason-building"])
        self.github.refuse = lambda method, path: method == "DELETE"
        self.run_script(B)
        self.run_script(S, minutes=20, LEAD="success", STATUS="success")
        self.github.refuse = None
        self.end()
        self.assertEqual(self.github.labels(11), {"mason-ticket"})
        self.assertEqual(self.starts(), 1)

    def test_c12_other_work_that_only_the_start_signal_made_ready_is_started_with_that_signal(self):
        self.github.blueprint(20)
        self.github.ticket(21, 20, blockers="- faadiallop/private#7")
        self.github.elsewhere["faadiallop/private#7"] = None
        self.lead(lambda at: self.github.ticket(11, labels=["mason-bench"]),
                  payload={"inputs": {"closed": "faadiallop/private#7"}})
        self.assertEqual(self.github.starts, [(REPO, "faadiallop/private#7")])


class T229C25WhatIsLeft(Run):

    def begin(self, minutes=0, cap="$22", **env):
        self.github.issues[10]["body"] = "New cost: $0\nBuilding cap: %s" % cap
        self.code = self.run_script(B, minutes=minutes, **env)
        return self.outputs().get("limit")

    def test_c25_the_first_lead_is_given_the_number_less_a_dollar(self):
        self.assertEqual(self.begin(), "21.00")
        self.assertEqual((self.records()[0]["cap"], self.records()[0]["limit"]), (22, 21))
        self.assertIn("$21.00", self.github.bodies(10)[0].split("<!--")[0])

    def test_c25_a_later_one_is_given_what_every_lead_before_it_left_less_a_dollar(self):
        self.past("400", cost=3.37)
        self.past("401", cost=5.5)
        self.assertEqual(self.begin(cap="$22.50"), "12.63")

    def test_c25_two_dollars_left_still_starts_a_lead_and_less_starts_none(self):
        self.past(cost=20.0)
        self.assertEqual(self.begin(), "1.00")
        self.setUp()
        self.past(cost=20.01)
        self.assertIsNone(self.begin())
        self.assertEqual(self.code, 0)
        record = self.records()[-1]
        self.assertEqual((record["how"], record["limit"], record["cost"]), ("building cap", 0, None))
        self.assertIn("no lead was started", self.github.bodies(10)[-1])

    def test_c25_only_what_the_workflow_wrote_is_counted(self):
        for who in (LEAD, PERSON):
            self.past(cost=20.0, who=who)
        self.assertEqual(self.begin(), "21.00")

    def test_c25_an_earlier_lead_whose_end_nothing_judged_is_counted_for_the_time_it_can_have_run(self):
        self.begin(cap="$60", GITHUB_RUN_ID="400")
        self.assertEqual(self.begin(cap="$60", minutes=40), "52.60")
        lost = self.records()[0]
        self.assertEqual((lost["how"], lost["minutes"]), ("machine lost", 40))
        self.setUp()
        self.begin(cap="$60", GITHUB_RUN_ID="400")
        self.assertEqual(self.begin(cap="$60", minutes=60 * 24), "39.80")

    def test_c25_a_blueprint_in_another_repo_gives_each_lead_its_number_less_a_dollar(self):
        self.github.elsewhere["faadiallop/bootcamp#5"] = {"state": "open", "labels": [], "body": "New cost: $0\nBuilding cap: $22"}
        for run in ("501", "502"):
            self.assertEqual(self.begin(BLUEPRINT="faadiallop/bootcamp#5", GITHUB_RUN_ID=run), "21.00")
        self.assertEqual(self.github.comments, {})

    def test_c24_a_number_that_was_changed_or_cannot_be_read_as_the_lead_would_start_gives_no_limit(self):
        self.github.edited(10, "stranger")
        self.assertIsNone(self.begin())
        self.assertEqual(self.code, 1)
        self.github.hands, self.github.no_graphql = {}, True
        self.assertIsNone(self.begin())
        self.assertEqual(self.github.comments, {})

    def test_c25_a_run_that_starts_no_lead_ends_as_one_that_reached_the_cap(self):
        self.past(cost=59.0)
        self.lead(self.close(11))
        self.assertIsNone(self.given)
        self.assertEqual((self.records()[-1]["how"], self.records()[-1]["limit"]), ("building cap", 0))
        self.assertEqual(self.starts(), 0)
        self.assertTrue(self.benched())


class T229C24RefusedAtItsTurn(Run):

    HAND = {"sender": {"login": OWNER}}

    def refuse(self):
        self.run_script(G, payload=self.HAND, HAS_TOKEN="true")
        self.assertEqual(self.outputs()["start"], "false")

    def test_c24_a_blueprint_refused_when_its_turn_comes_is_told_of_once_and_not_started_again(self):
        self.github.edited(10, "claude")
        self.refuse()
        self.end(BLUEPRINT="none")
        self.assertEqual(self.starts(), 0)
        self.assertEqual(len(self.github.bodies(10)), 1)

    def test_c24_the_number_recommended_adds_what_its_leads_have_used_already(self):
        self.past(cost=10.25)
        self.github.edited(10, "claude")
        self.refuse()
        self.assertIn("Building cap: $16.25", self.github.bodies(10)[-1])
        self.assertIn("$10.25 already used", self.github.bodies(10)[-1])


class T229C26Estimates(Run):

    def used(self):
        return R.used(self.records())

    def test_c26_what_each_lead_cost_is_added_up_and_none_of_it_is_an_estimate(self):
        self.past("400", cost=3.37)
        self.past("401", cost=0.54)
        self.assertEqual(self.used(), (3.91, 0))

    def test_c26_a_lead_that_left_no_cost_is_counted_at_16_cents_a_minute(self):
        for cost in (None, 0):
            with self.subTest(cost=cost):
                self.setUp()
                self.past("400", cost=3.37)
                self.past("401", cost=cost, how="cut off", minutes=33)
                self.assertEqual(self.used(), (8.65, 5.28))
                said = self.github.bodies(10)[1].split("<!--")[0]
                self.assertIn("$5.28", said)
                self.assertIn("estimate", said)

    def test_c26_but_never_at_more_than_the_limit_it_was_given(self):
        self.past(cost=None, how="machine lost", minutes=180, limit=21)
        self.assertEqual(self.used(), (21, 21))

    def test_c26_a_lead_whose_end_is_not_yet_told_counts_for_its_whole_limit(self):
        self.past(cost=None, how=None, ended=None, minutes=None, limit=21)
        self.assertEqual(self.used(), (21, 21))

    def test_c26_a_run_whose_lead_never_began_used_nothing(self):
        self.lead(outcome="skipped", status="failure")
        self.end(GITHUB_RUN_ID="502", BUILD="failure", minutes=50)
        self.assertEqual(len(self.records()), 2)
        self.assertEqual(self.used(), (0, 0))


class T229C27ReachesTheCap(Run):

    def setUp(self):
        super().setUp()
        self.github.blueprint(10, cap="$22")
        self.github.ticket(12)
        self.github.ticket(13)

    def costs(self, dollars, subtype="error_max_budget_usd"):
        self.keep([{"type": "result", "subtype": subtype, "is_error": subtype != "success", "num_turns": 9,
                    "total_cost_usd": dollars, "modelUsage": {}, "permission_denials": []}])

    def stopped(self, work=lambda at: None, dollars=21.04, **more):
        def whole(at):
            work(at)
            self.costs(dollars, **more)
        self.lead(whole, outcome="success" if more else "failure", status="success" if more else "failure")

    def told(self, *words):
        self.assertEqual(self.starts(), 0)
        self.assertTrue(self.benched())
        said = [b for b in self.github.bodies(10) if "mason-lead:" not in b]
        self.assertEqual(len(said), 1)
        for word in ("@" + OWNER, "building cap of $22 ", *words):
            self.assertIn(word, said[0])
        return said[0]

    def test_c27_it_stops_keeps_what_is_done_and_asks_him_with_the_number_that_would_finish_it(self):
        def work(at):
            self.close(11)(at)
            self.github.refs["mason/t12"] = "new"
            self.github.ticket(12, labels=["mason-building"])
        self.github.refs = {"mason/b10": "base"}
        self.stopped(work)
        said = self.told("$21.04", "Building cap: $29.04", "$10 an hour")
        left, done = said.split("- Unfinished:")[1].split("- Done:")
        self.assertIn("#11", done)
        self.assertNotIn("#12", done)
        self.assertNotIn("#11", left)
        self.assertIn("#12 (its saved work is kept)", left)
        self.assertIn("#13", left)
        self.assertNotIn("estimate", said)
        self.assertEqual(self.github.issues[11]["state"], "closed")
        self.assertEqual(self.github.labels(12), {"mason-ticket"})
        self.assertEqual((self.records()[0]["how"], self.records()[0]["next"]), ("building cap", 0))

    def test_c27_so_does_one_whose_lead_ended_by_itself_with_less_than_two_dollars_left(self):
        self.stopped(self.close(11), dollars=20.5, subtype="success")
        self.told("$20.50", "Building cap: $28.50")

    def test_c27_that_no_lead_starts_with_so_little_left_is_said_only_where_so_little_is_left(self):
        for dollars, said in ((21.04, True), (19.5, False)):
            with self.subTest(dollars=dollars):
                self.setUp()
                self.stopped(self.close(11), dollars=dollars)
                self.assertEqual("No lead starts with less than $2 of it left." in self.told("stopped with work left"), said)

    def test_c27_two_dollars_left_is_no_end(self):
        self.stopped(self.close(11), dollars=20.0, subtype="success")
        self.assertEqual(self.starts(), 1)
        self.assertFalse(self.benched())

    def test_c27_the_leads_before_are_counted_and_the_cap_is_told_before_the_count_of_restarts(self):
        self.past(cost=12.0, restart=2, next=3)
        self.stopped(self.close(11), dollars=9.0)
        self.assertEqual(self.records()[-1]["restart"], 3)
        self.assertNotIn("third restart", self.told("$21.00", "Building cap: $29.00"))

    def test_c27_a_part_that_is_an_estimate_is_said_to_be_one(self):
        self.past(cost=1.0)
        self.run_script(B)
        self.close(11)(self.stamp(5))
        self.run_script(S, minutes=180, LEAD="failure", STATUS="failure")
        self.end(minutes=180)
        self.told("$21.00", "$20.00 of it is an estimate", "Building cap: $29.00")

    def test_c27_with_every_ticket_closed_the_review_and_the_pull_request_are_what_is_left(self):
        def work(at):
            for number in (11, 12, 13):
                self.close(number)(at)
        self.stopped(work)
        said = self.told("Building cap: $25.04")
        self.assertIn("- Unfinished: the last review and the merge\n", said)

    def test_c27_a_ticket_he_dropped_is_neither_done_nor_left(self):
        self.github.ticket(12, state="closed", reason="not_planned")
        self.stopped(self.close(11))
        self.assertNotIn("#12", self.told("Building cap: $27.04"))

    def test_c27_a_build_that_had_finished_ends_as_finished_whatever_its_last_cost(self):
        def work(at):
            for number in (11, 12, 13):
                self.close(number)(at)
            self.github.pull("mason/b10")
        self.stopped(work)
        self.assertFalse(self.benched())
        self.assertEqual((self.starts(), len(self.github.bodies(10))), (0, 1))

    def test_c27_work_that_waits_on_him_is_not_benched_a_second_time_for_the_cap(self):
        def work(at):
            for number in (11, 12, 13):
                self.github.ticket(number, labels=["mason-bench"])
        self.stopped(work, dollars=20.5, subtype="success")
        self.assertFalse(self.benched())
        self.assertEqual(self.starts(), 0)

    def test_c27_a_run_too_poor_to_start_a_lead_says_the_same(self):
        self.past(cost=21.04)
        self.lead()
        self.told("$21.04", "Building cap: $31.04")

    def test_c28_with_a_new_number_the_next_lead_carries_on_with_all_that_was_used_still_counted(self):
        self.stopped(self.close(11))
        self.github.blueprint(10, cap="$29.04")
        self.github.edited(10, OWNER)
        self.lead(self.close(12))
        self.assertEqual(self.given, "7.00")


class T230C29OneMessage(Run):

    def setUp(self):
        super().setUp()
        self.github.blueprint(10, cap="$22")
        self.github.ticket(12)

    def messages(self, number):
        return [b for b in self.github.bodies(number) if b.startswith("@" + OWNER)]

    def told(self, first, *words, on=90, benched=False):
        """The one message of the build: its first sentence, then what else it says."""
        self.assertEqual({n: len(self.messages(n)) for n in (10, 90) if self.messages(n)}, {on: 1})
        said = self.messages(on)[0]
        self.assertEqual(said.split("\n")[0].split(". ")[0].rstrip("."),
                         "@%s: the build of blueprint #10 %s" % (OWNER, first))
        for word in words:
            self.assertIn(word, said)
        self.assertEqual(self.benched(), benched)
        return said

    def costs(self, dollars, subtype="success"):
        self.keep([{"type": "result", "subtype": subtype, "is_error": subtype != "success", "num_turns": 9,
                    "total_cost_usd": dollars, "modelUsage": {}, "permission_denials": []}])

    def merges(self, at):
        for number in (11, 12):
            self.close(number)(at)
        self.github.issues[10].update(state="closed")
        self.github.pulls[0].update(state="closed", draft=False, merged_at=at)

    def test_c29_a_build_that_merged_says_so_on_the_pull_request_it_merged(self):
        def work(at):
            self.costs(3.37)
            self.merges(at)
        self.github.pull("mason/b10", draft=True)
        self.lead(work)
        self.told("is merged, in pull request #90", "- Unfinished: nothing", "- Restarts: 0 of 3 used",
                  "$3.37 of its $22 building cap", "- What you can do: nothing is needed")

    def test_c29_a_pull_request_merged_in_an_earlier_build_is_not_this_ones(self):
        self.github.pull("mason/b10", state="closed", merged_at="2026-12-23T10:00:00Z")
        self.lead(lambda at: self.github.ticket(11, labels=["mason-bench"]) or self.close(12)(at))
        self.told("waits for your answer on #11", on=10)

    def test_c29_a_build_that_is_ready_waits_for_his_yes(self):
        def work(at):
            for number in (11, 12):
                self.close(number)(at)
            self.github.pulls[0].update(draft=False)
        self.github.pull("mason/b10", draft=True)
        self.lead(work)
        self.told("is ready and waits for your yes: pull request #90 is marked ready", "- Unfinished: the merge",
                  "merge pull request #90")

    def test_c29_a_build_whose_ticket_is_on_the_bench_waits_for_his_answer(self):
        def work(at):
            self.github.ticket(11, labels=["mason-bench"])
            self.github.ticket(12, blockers="- #11")
        self.github.pull("mason/b10", draft=True)
        self.lead(work)
        self.told("waits for your answer on #11", "#11 (on the bench)", "#12 (waits on #11)", "the last review and the merge",
                  "take `mason-bench` off #11, last")

    def test_c29_so_does_one_whose_lead_put_the_blueprint_itself_there(self):
        self.github.pull("mason/b10", draft=True)
        self.lead(lambda at: self.github.issues[10]["labels"].append({"name": "mason-bench"}))
        self.told("waits for your answer on #10", "take `mason-bench` off #10, last", benched=True)

    def test_c29_a_build_that_waits_on_an_issue_elsewhere_names_it(self):
        self.github.elsewhere["faadiallop/other#7"] = {"state": "open"}

        def work(at):
            self.close(11)(at)
            self.github.ticket(12, blockers="- faadiallop/other#7")
        self.github.pull("mason/b10", draft=True)
        self.lead(work)
        self.told("waits on another issue: faadiallop/other#7", "#12 (waits on faadiallop/other#7)", "- Done: #11")

    def test_c29_a_build_that_reached_its_cap_says_what_was_used_and_what_would_finish_it(self):
        def work(at):
            self.costs(21.04, "error_max_budget_usd")
            self.close(11)(at)
        self.github.pull("mason/b10", draft=True)
        self.lead(work, outcome="failure", status="failure")
        self.told("reached its building cap of $22 and stopped with work left", "$21.04 of its $22 building cap",
                  "Building cap: $27.04", benched=True)

    ITSELF = "You need do nothing, unless a comment on the bench names you"

    def test_n14_a_stop_that_the_scheduled_run_answers_says_that_he_need_do_nothing(self):
        def capped(at):
            self.costs(21.04, "error_max_budget_usd")
            self.close(11)(at)

        def benched(at):
            self.github.ticket(11, labels=["mason-bench"])
            self.github.ticket(12, blockers="- #11")
        for name, work, first, ends, bench in (
                ("the cap", capped, "reached its building cap of $22 and stopped with work left", "failure", True),
                ("a ticket", benched, "waits for your answer on #11", "success", False)):
            with self.subTest(name=name):
                self.setUp()
                self.github.pull("mason/b10", draft=True)
                self.lead(work, outcome=ends, status=ends)
                self.told(first, self.ITSELF, benched=bench)

    def test_n14_so_do_a_restart_that_did_nothing_the_third_one_and_one_that_github_refused(self):
        for why in ("nothing", "restarts", "refused"):
            with self.subTest(why=why):
                self.assertTrue(M.answers_itself(10, why, [], None))
        for why in ("token", "failed", "cancelled"):
            with self.subTest(why=why):
                self.assertFalse(M.answers_itself(10, why, [], None))

    def test_n14_nor_does_a_build_whose_pull_request_waits_for_his_yes_whatever_is_on_the_bench(self):
        self.github.ticket(11, labels=["mason-bench"])
        for draft in (True, False):
            with self.subTest(draft=draft):
                self.assertEqual(M.answers_itself(10, None, list(self.github.issues.values()), {"draft": draft}), draft)

    def test_n14_one_that_only_he_can_answer_does_not_say_so(self):
        def ready(at):
            self.merges(at)
            self.github.pulls[0].update(state="open", draft=False, merged_at=None)
        for name, work, env in (("his yes", ready, {}), ("a secret", self.close(11), {"MASON_START_TOKEN": ""})):
            with self.subTest(name=name):
                self.setUp()
                self.github.pull("mason/b10", draft=True)
                self.lead(work, **env)
                said, = [b for n in (10, 90) for b in self.messages(n)]
                self.assertNotIn(self.ITSELF, said)

    def test_c29_a_build_that_was_cancelled_says_so(self):
        self.github.pull("mason/b10", draft=True)
        self.lead(self.close(11), outcome="cancelled", status="cancelled")
        self.told("was cancelled while its lead was at work", "- Unfinished: #12", "take `mason-bench` off #10", benched=True)

    def test_c29_one_that_was_cancelled_with_only_his_answer_left_says_both(self):
        self.github.pull("mason/b10", draft=True)
        self.lead(lambda at: [self.github.ticket(n, labels=["mason-bench"]) for n in (11, 12)], outcome="cancelled",
                  status="cancelled")
        self.told("waits for your answer on #11 and #12", "It was cancelled while its lead was at work", "off #10",
                  benched=True)

    def test_c29_a_cancelled_build_that_had_merged_ends_as_merged(self):
        self.github.pull("mason/b10", draft=True)
        self.lead(self.merges, outcome="cancelled", status="cancelled")
        self.assertNotIn("cancelled", self.told("is merged, in pull request #90"))

    def test_c29_a_build_that_stopped_with_work_left_says_why_and_what_every_lead_used(self):
        self.github.pull("mason/b10", draft=True)
        self.lead(lambda at: self.costs(3.0))
        self.assertEqual((self.messages(10), self.messages(90)), ([], []))
        self.lead(outcome="failure", status="failure")
        self.told("stopped with work left: the last restart finished nothing new", "it met an error", "- Restarts: 1 of 3 used",
                  "$6.20 of its $22 building cap", "$3.20 of it is an estimate", "take `mason-bench` off #10", benched=True)

    def test_c29_nothing_is_said_while_a_restart_follows(self):
        for number in range(13, 20):
            self.github.ticket(number)
        self.github.pull("mason/b10", draft=True)
        for number in range(11, 14):
            self.lead(self.close(number))
            self.assertEqual((self.messages(10), self.messages(90)), ([], []))
        self.lead(self.close(14))
        self.told("stopped with work left: the third restart ended before the work was done", "- Restarts: 3 of 3 used",
                  benched=True)

    def test_c29_with_no_pull_request_the_message_goes_on_the_blueprints_issue(self):
        self.lead(lambda at: self.github.ticket(11, labels=["mason-bench"]) or self.close(12)(at))
        self.told("waits for your answer on #11", on=10)

    def test_c29_nor_does_it_go_on_a_pull_request_that_was_closed(self):
        self.github.pull("mason/b10", state="closed")
        self.lead(lambda at: [self.close(n)(at) for n in (11, 12)])
        self.told("stopped with work left: pull request #90 was closed without a merge", on=10)

    def test_c29_a_blueprint_that_was_closed_without_a_merge_says_so(self):
        self.github.pull("mason/b10", draft=True)
        self.lead(lambda at: self.github.issues[10].update(state="closed"))
        self.told("stopped with work left: its blueprint's issue was closed")

    def test_c29_a_pull_request_that_takes_no_comment_sends_the_message_to_the_blueprints_issue(self):
        self.github.pull("mason/b10", draft=True)
        self.github.refuse = lambda method, path: path.endswith("/issues/90/comments")
        self.lead(outcome="cancelled", status="cancelled")
        self.told("was cancelled while its lead was at work", on=10, benched=True)

    def test_c29_an_issue_on_the_bench_names_him_and_says_why_in_the_leads_record_and_calls_him_only_once(self):
        self.github.pull("mason/b10", draft=True)
        self.lead(outcome="cancelled", status="cancelled")
        self.assertEqual(len(self.github.bodies(10)), 1)
        record = self.github.bodies(10)[0].split("<!--")[0]
        for word in ("`%s`" % OWNER, "was cancelled while its lead was at work", "`mason-bench` off #10",
                     self.github.comments[90][0]["html_url"]):
            self.assertIn(word, record)
        self.assertNotIn("@", self.github.bodies(10)[0])

    def test_c29_the_message_is_sent_once_though_the_job_is_run_again(self):
        self.github.pull("mason/b10", draft=True)
        self.lead(outcome="cancelled", status="cancelled")
        self.end(minutes=30)
        self.told("was cancelled while its lead was at work", benched=True)


class T230C30NoRestart(Run):

    def setUp(self):
        super().setUp()
        self.github.ticket(12)
        self.github.pull("mason/b10", draft=True)

    def told(self, *words, used):
        self.assertTrue(self.benched())
        self.assertEqual(self.records()[-1]["next"], 0)
        said = [b for n in (10, 90) for b in self.github.bodies(n) if b.startswith("@")]
        self.assertEqual(len(said), 1)
        for word in ("stopped with work left", "- Restarts: %d of 3 used" % used, *words):
            self.assertIn(word, said[0])

    def test_c30_a_restart_that_could_not_be_sent_counts_as_none(self):
        for name, setup, env, word in (
                ("refused", lambda: setattr(self.github, "refuse_starts", True), {}, "GitHub refused the start"),
                ("no token", lambda: None, {"MASON_START_TOKEN": ""}, "add that secret, then take `mason-bench` off #10")):
            with self.subTest(name=name):
                self.setUp()
                self.lead(self.close(11))
                setup()
                self.lead(self.close(12), **env)
                self.told(word, used=1)

    def test_c30_a_restart_that_failed_before_its_lead_began_counts_as_none_and_is_not_followed(self):
        self.lead(self.close(11))
        self.lead(outcome="skipped", status="failure")
        self.assertEqual(self.starts(), 1)
        self.told("the last restart failed before its lead began", "Actions tab", used=0)

    def test_c30_nor_is_the_third(self):
        for number in range(13, 20):
            self.github.ticket(number)
        for number in (11, 12, 13):
            self.lead(self.close(number))
        self.lead(outcome="skipped", status="failure")
        self.told("the last restart failed before its lead began", used=2)

    def test_c30_so_does_one_that_died_before_its_record_was_begun(self):
        self.lead(self.close(11))
        self.end(minutes=62, GITHUB_RUN_ID="502", BUILD="failure")
        self.assertEqual(self.starts(), 1)
        self.told("the last restart failed before its lead began", used=0)


class T230C31NothingPassedOn(Run):

    def setUp(self):
        super().setUp()
        self.github.ticket(12)
        self.github.pull("mason/b10", draft=True)

    def building(self, number, blueprint=10):
        return lambda at: self.github.ticket(number, blueprint, labels=["mason-building"])

    def messages(self):
        return [b for n in (10, 20, 90) for b in self.github.bodies(n) if b.startswith("@")]

    def test_c31_when_the_machine_is_lost_the_ticket_goes_back_the_restart_follows_and_the_message_still_comes(self):
        self.lose(self.building(11))
        self.assertEqual(self.github.labels(11), {"mason-ticket"})
        self.assertEqual((self.starts(), self.messages()), (1, []))
        self.assertEqual((self.records()[0]["how"], self.records()[0]["next"]), ("machine lost", 1))
        self.lose(self.building(11))
        self.assertEqual(self.github.labels(11), {"mason-ticket"})
        self.assertEqual((self.starts(), len(self.messages())), (1, 1))
        for word in ("stopped with work left: the last restart finished nothing new. Its last lead: its machine was lost",
                     "- Restarts: 1 of 3 used"):
            self.assertIn(word, self.github.bodies(90)[0])

    def test_c31_the_blueprint_is_the_one_whose_record_this_run_began_whatever_the_gate_chose(self):
        self.github.blueprint(20)
        self.github.ticket(21, 20)
        for named in ("#20", ""):
            self.setUp()
            self.lose(self.building(11), BLUEPRINT=named)
            self.assertEqual(self.github.labels(11), {"mason-ticket"})
            self.assertEqual(self.records()[0]["next"], 1)

    def test_c31_a_ticket_that_another_build_marked_is_left_alone(self):
        self.github.blueprint(20)
        self.github.ticket(21, 20)

        def work(at):
            self.building(11)(at)
            self.run_script(B, minutes=12, GITHUB_RUN_ID="502", BLUEPRINT="#20")
            self.building(21, 20)(at)
        self.lose(work)
        self.assertEqual(self.github.labels(11), {"mason-ticket"})
        self.assertEqual(self.github.labels(21), {"mason-ticket", "mason-building"})

    def test_c31_so_is_one_that_a_later_build_of_the_same_blueprint_marked(self):
        def work(at):
            self.run_script(B, minutes=12, GITHUB_RUN_ID="502")
            self.building(11)(at)
        self.lose(work)
        self.assertIn("mason-building", self.github.labels(11))
        self.assertEqual((self.starts(), self.messages(), self.benched()), (0, [], False))

    def test_c31_and_where_the_lost_run_had_not_begun_its_record(self):
        self.run_script(B, minutes=12, GITHUB_RUN_ID="502")
        self.building(11)(self.stamp(13))
        self.end(minutes=15, BUILD="failure")
        self.assertIn("mason-building", self.github.labels(11))
        self.assertEqual((self.starts(), self.messages(), len(self.records())), (0, [], 1))

    def test_c31_no_start_is_sent_for_other_work_while_a_later_build_is_at_work(self):
        self.github.blueprint(20)
        self.github.ticket(21, 20)
        self.github.ticket(22, 20)

        def work(at):
            for number in (11, 12):
                self.github.ticket(number, labels=["mason-bench"])
            self.run_script(B, minutes=12, GITHUB_RUN_ID="502", BLUEPRINT="#20")
        self.lose(work)
        self.assertEqual((self.starts(), len(self.messages())), (0, 1))

    def test_c31_other_repositories_that_wait_on_an_issue_this_lead_closed_are_still_started(self):
        self.github.comment(12, "Waited on by: faadiallop/third#2")
        self.close(12)("2026-12-24T09:50:00Z")
        self.github.ticket(13, labels=["mason-bench"])

        def work(at):
            self.close(11)(at)
            self.github.comment(11, "Waited on by: faadiallop/other#7")
        self.lose(work, SINCE="2026-12-24T09:40:00Z")
        self.assertEqual(self.github.starts, [("faadiallop/other", REPO + "#11")])

    def test_c31_a_run_cancelled_as_its_machine_went_is_a_cancelled_one(self):
        self.lose(self.building(11), BUILD="cancelled")
        self.assertEqual((self.starts(), self.records()[0]["how"], self.benched()), (0, "cancelled", True))
        self.assertIn("was cancelled while its lead was at work", self.messages()[0])

    def test_c31_a_lost_lead_is_counted_for_no_longer_than_it_could_have_run(self):
        self.github.blueprint(10, cap="$60")
        self.lose(minutes=400)
        self.assertEqual((self.records()[0]["minutes"], R.used(self.records())[0]), (120, 19.2))


class T230C31ACallThatFailsOnce(Run):

    GITHUB = Shaky

    def by_itself(self, work, outcome="success", status="success", cost=2.0, subtype="success"):
        self.run_script(B)
        work(self.stamp(10))
        self.keep([{"type": "result", "subtype": subtype, "is_error": subtype != "success", "num_turns": 9,
                    "total_cost_usd": cost, "modelUsage": {}, "permission_denials": []}])
        self.run_script(S, minutes=20, LEAD=outcome, STATUS=status)
        return {"LEAD": outcome, "BUILD": status}

    def restarted(self):
        self.github.comment(11, "Waited on by: faadiallop/other#7")
        return self.by_itself(self.close(11))

    def merged(self):
        def work(at):
            for number in (11, 12):
                self.close(number)(at)
            self.github.issues[10].update(state="closed")
            self.github.pulls[0].update(state="closed", draft=False, merged_at=at)
        return self.by_itself(work)

    def ready(self):
        def work(at):
            for number in (11, 12):
                self.close(number)(at)
            self.github.pulls[0].update(draft=False)
        return self.by_itself(work)

    def waits(self):
        return self.by_itself(lambda at: [self.github.ticket(n, labels=["mason-bench"]) for n in (11, 12)])

    def capped(self):
        return self.by_itself(self.close(11), "failure", "failure", 59.5, "error_max_budget_usd")

    def cancelled(self):
        self.github.pulls.clear()
        return self.by_itself(self.close(11), "cancelled", "cancelled", 0, "none")

    def lost(self):
        self.github.refs = {"mason/b10": "base"}
        self.run_script(B)
        self.github.refs["mason/t12"] = "new"
        self.github.ticket(11, labels=["mason-building"])
        return {"BUILD": "failure", "BLUEPRINT": ""}

    def never_began(self):
        self.past(cost=1.0)
        return {"BUILD": "failure"}

    def abroad(self):
        self.github.issues = {}
        self.github.elsewhere["faadiallop/bootcamp#5"] = {"state": "open", "labels": [], "body": "New cost: $0\nBuilding cap: $60"}
        self.github.ticket(11, "faadiallop/bootcamp#5")
        return {"BLUEPRINT": "faadiallop/bootcamp#5", "LEAD": "success"}

    def after(self, ending, at=None, lost=False):
        self.setUp()
        self.github.ticket(12)
        self.github.pull("mason/b10", draft=True)
        env = ending()
        self.github.asked, self.github.at, self.github.lost = [], at, lost
        self.assertEqual(self.end(**env), 0)
        return {"comments": {n: self.github.bodies(n) for n in self.github.comments},
                "labels": {n: self.github.labels(n) for n in self.github.issues}, "starts": sorted(set(self.github.starts))}

    def test_c31_the_end_job_does_the_same_whichever_of_its_calls_fails_once(self):
        endings = {self.restarted: "restart 1 of 3", self.merged: "is merged", self.ready: "waits for your yes",
                   self.waits: "waits for your answer", self.capped: "reached its building cap",
                   self.cancelled: "was cancelled while", self.lost: "restart 1 of 3",
                   self.never_began: "failed before its lead began", self.abroad: "closed no ticket here"}
        for ending, word in endings.items():
            whole = self.after(ending)
            self.assertIn(word, "".join(sum(whole["comments"].values(), [])))
            calls = [" ".join(asked)[:90] for asked in self.github.asked]
            self.assertGreater(len(calls), 4)
            for at, call in enumerate(calls):
                for lost in (False, True):
                    with self.subTest(ending=ending.__name__, call=call, lost=lost):
                        self.assertEqual(self.after(ending, at, lost), whole)

    def test_c20_the_stop_step_fills_in_the_same_record_whichever_of_its_calls_fails_once(self):
        def stop(at=None, lost=False):
            self.setUp()
            self.github.refs = {"mason/b10": "base"}
            self.github.ticket(12, labels=["mason-building"])
            self.run_script(B)
            self.close(11)(self.stamp(5))
            self.github.refs["mason/t12"] = "new"
            self.keep([{"type": "result", "subtype": "success", "num_turns": 9, "total_cost_usd": 2.0}])
            self.github.asked, self.github.at, self.github.lost = [], at, lost
            self.assertEqual(self.run_script(S, minutes=20, LEAD="success", STATUS="success"), 0)
            return self.github.bodies(10), self.github.labels(12)
        whole = stop()
        self.assertEqual((self.records()[0]["how"], self.records()[0]["cost"]), ("by itself", 2.0))
        calls = [" ".join(asked)[:90] for asked in self.github.asked]
        self.assertGreater(len(calls), 4)
        for at, call in enumerate(calls):
            for lost in (False, True):
                with self.subTest(call=call, lost=lost):
                    self.assertEqual(stop(at, lost), whole)


class T230C31AReadRefusedForGood(Run):
    """What a lead saved cannot be read, so it counts as nothing saved, and the start, the bench and the message still come."""

    READS = ("/git/matching-refs/", "/compare/")

    def setUp(self):
        super().setUp()
        self.github.ticket(12)
        self.github.ticket(13)
        self.github.refs = {"mason/b10": "base", "mason/t12": "old"}

    def refuse(self, *words):
        self.github.refuse = lambda method, path: any(word in path for word in words)

    def saves(self, sha):
        return lambda at: self.github.refs.update({"mason/t12": sha})

    def saved(self):
        return [r["finished"]["saved"] for r in self.records()]

    def test_c31_a_lead_is_followed_and_a_restart_benched_with_its_message(self):
        for read in self.READS:
            with self.subTest(read=read):
                self.setUp()
                self.refuse(read)
                self.lead(self.saves("one"))
                self.assertEqual((self.starts(), self.benched()), (1, False))
                self.lead(self.saves("two"))
                self.assertEqual((self.saved(), self.starts(), self.benched()), ([[], []], 1, True))
                self.assertIn("the last restart finished nothing new", self.github.bodies(10)[-1])

    def test_c31_so_is_a_lead_whose_machine_was_lost_by_the_end_job_or_the_next_begin(self):
        for read in self.READS:
            with self.subTest(read=read):
                self.setUp()
                self.refuse(read)
                self.lose(self.saves("one"))
                self.assertEqual((self.saved(), self.starts()), ([[]], 1))
                self.setUp()
                self.run_script(B, GITHUB_RUN_ID="400")
                self.saves("one")(None)
                self.refuse(read)
                self.run_script(B, minutes=30)
                self.assertEqual((self.records()[0]["how"], self.outputs()["limit"]), ("machine lost", "54.20"))

    def test_c31_one_branch_that_cannot_be_compared_hides_no_other(self):
        self.refuse("...orphan")

        def work(at):
            self.saves("orphan")(at)
            self.github.refs["mason/t13"] = "new"
        self.lead(work)
        self.assertEqual(self.saved(), [[13]])

    def test_c31_where_the_branches_were_not_read_before_the_lead_none_counts_as_saved_by_it(self):
        self.refuse("/git/matching-refs/")
        self.run_script(B)
        self.github.refuse = None
        self.run_script(S, minutes=20, LEAD="success", STATUS="success")
        self.assertEqual(self.saved(), [[]])


class T230C29AStepRefusedForGood(Run):

    def setUp(self):
        super().setUp()
        self.github.ticket(12)
        self.github.pull("mason/b10", draft=True)

    def ends(self, refused):
        self.run_script(B)
        self.run_script(S, minutes=20, LEAD="cancelled", STATUS="cancelled")
        self.github.refuse = lambda method, path: method == refused[0] and refused[1] in path
        self.end(BUILD="cancelled", LEAD="cancelled")
        said = [b for b in self.github.bodies(90) if b.startswith("@")]
        self.assertEqual(len(said), 1)
        self.assertIn("was cancelled while its lead was at work", said[0])
        self.assertEqual(self.starts(), 0)
        return said[0]

    def test_c29_the_message_comes_though_the_records_edit_is_refused(self):
        self.ends(("PATCH", "/issues/comments/"))
        self.assertTrue(self.benched())

    def test_c29_the_message_comes_though_the_bench_label_is_refused_and_says_how_to_go_on_without_it(self):
        said = self.ends(("POST", "/labels"))
        self.assertFalse(self.benched())
        self.assertIn("GitHub refused to put `mason-bench` on #10, so start the `Mason` workflow by hand instead", said)
        self.assertNotIn("On the bench", self.github.bodies(10)[0])

    def test_c18_a_comment_refused_for_good_does_not_stop_the_starts_that_follow(self):
        self.github.comment(11, "Waited on by: faadiallop/other#7")
        self.github.refuse = lambda method, path: path.endswith(("other/actions/workflows/mason.yml/dispatches", "issues/10/comments"))
        self.github.blueprint(20)
        self.github.ticket(21, 20)
        with mock.patch.object(self.github, "refuse", None):
            self.run_script(B)
            self.close(11)(self.stamp(5))
            self.close(12)(self.stamp(5))
            self.github.pulls[0].update(draft=False)
            self.run_script(S, minutes=20, LEAD="success", STATUS="success")
        self.end()
        self.assertEqual(self.github.starts, [(REPO, None)])


class T230C30TheGateFailed(Run):

    HAND = {"sender": {"login": OWNER}}

    def no_gate(self, run="502", payload=None):
        return self.end(minutes=62, GITHUB_RUN_ID=run, GATE="failure", BUILD="skipped", BLUEPRINT="", SINCE="",
                        payload=payload or self.HAND)

    def test_c30_a_restart_whose_gate_failed_counts_as_none_and_the_message_is_sent(self):
        self.github.ticket(12)
        self.lead(self.close(11))
        self.no_gate()
        self.assertEqual((self.starts(), self.benched()), (1, True))
        self.assertIn("the last restart failed before its lead began", self.github.bodies(10)[-1])
        self.assertIn("- Restarts: 0 of 3 used", self.github.bodies(10)[-1])

    def test_c30_a_run_that_nobody_meant_as_a_start_or_that_has_no_work_says_nothing(self):
        self.no_gate(payload={"action": "labeled", "sender": {"login": "claude[bot]"}, "label": {"name": "mason-building"}})
        self.github.ticket(11, labels=["mason-bench"])
        self.no_gate()
        self.assertEqual((self.github.comments, self.github.starts), ({}, []))

    def test_c30_nor_does_one_that_failed_while_a_lead_is_at_work(self):
        self.github.ticket(12)
        self.run_script(B)
        self.no_gate()
        self.assertEqual((self.starts(), self.benched(), len(self.github.bodies(10))), (0, False, 1))

    def test_c30_a_blueprint_of_another_repository_is_not_started_over_and_over(self):
        self.github.issues = {}
        self.github.elsewhere["faadiallop/bootcamp#5"] = {"state": "open", "labels": [], "body": "New cost: $0\nBuilding cap: $60"}
        self.github.ticket(11, "faadiallop/bootcamp#5")
        self.no_gate()
        self.assertEqual(self.github.starts, [])


class T230C29RefusedBeforeALead(Run):

    def gate(self, **env):
        self.run_script(G, payload={"sender": {"login": OWNER}}, **{"HAS_TOKEN": "true", **env})
        self.assertEqual(self.outputs()["start"], "false")
        self.assertTrue(self.benched())

    def test_c29_a_start_refused_for_its_building_cap_sends_the_same_message_on_the_pull_request(self):
        self.github.pull("mason/b10", draft=True)
        self.github.blueprint(10, cap=None)
        self.gate()
        said = self.github.bodies(90)
        self.assertEqual(len(said), 1)
        self.assertTrue(said[0].startswith(
            "@faadiallop: the build of blueprint #10 waits for your answer: no lead was started, since it has no building cap"))
        for word in ("- Unfinished: #11, the last review and the merge", "- Restarts: 0 of 3 used", "$0.00",
                     "Building cap: $6.00", "take `mason-bench` off #10, last"):
            self.assertIn(word, said[0])

    def test_c29_so_does_one_refused_for_want_of_the_claude_secret(self):
        self.github.pull("mason/b10", draft=True)
        self.past(cost=3.37, next=0)
        self.gate(HAS_TOKEN="false")
        said = self.github.bodies(90)
        self.assertEqual(len(said), 1)
        for word in ("@faadiallop: the build of blueprint #10 waits for your answer: no lead was started", "CLAUDE_CODE_OAUTH_TOKEN", "$3.37 of its $60 building cap"):
            self.assertIn(word, said[0])

    def test_c29_the_issue_on_the_bench_then_carries_a_comment_that_names_him_without_calling_him_again(self):
        self.github.pull("mason/b10", draft=True)
        self.github.blueprint(10, cap=None)
        self.gate()
        said = self.github.bodies(10)
        self.assertEqual(len(said), 1)
        for word in ("`%s`" % OWNER, "no building cap", "Building cap: $6.00", self.github.comments[90][0]["html_url"]):
            self.assertIn(word, said[0])
        self.assertNotIn("@", said[0])

    def test_c29_whichever_read_is_refused_for_good_no_blueprint_is_benched_in_silence(self):
        def gate(refused):
            self.setUp()
            self.github.blueprint(10, cap=None)
            self.reads = 0

            def refuse(method, path):
                self.reads += method == "GET"
                return method == "GET" and self.reads == refused
            self.github.refuse = refuse
            try:
                self.run_script(G, payload={"sender": {"login": OWNER}}, HAS_TOKEN="true")
            except subprocess.CalledProcessError:
                pass
            return self.benched(), len(self.github.bodies(10))
        self.assertEqual(gate(None), (True, 1))
        for refused in range(1, self.reads + 1):
            with self.subTest(read=refused):
                self.assertIn(gate(refused), ((True, 1), (False, 0)))

    def test_c29_with_no_pull_request_the_blueprints_issue_carries_the_message_alone(self):
        self.github.blueprint(10, cap=None)
        self.gate()
        self.assertEqual(len(self.github.bodies(10)), 1)
        self.assertTrue(self.github.bodies(10)[0].startswith("@faadiallop: the build of blueprint #10 waits for your answer"))


if __name__ == "__main__":
    unittest.main()
