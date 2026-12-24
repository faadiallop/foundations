import datetime
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mason_begin as B  # noqa: E402
import mason_gate as G  # noqa: E402
import mason_record as R  # noqa: E402
import mason_stop as S  # noqa: E402
from fake_git_server import Server  # noqa: E402
from fake_github import GitHub, OWNER as PERSON  # noqa: E402

OWNER = "faadiallop"


def issue(number, labels, state="open"):
    return {"number": number, "state": state, "labels": [{"name": n} for n in labels]}


def ticket(number, labels=(), state="open"):
    return issue(number, ["mason-ticket", *labels], state)


class C8StopPutsBackBuilding(unittest.TestCase):

    def test_c8_building_ticket_is_put_back(self):
        self.assertEqual(S.building([ticket(11, ["mason-building"])]), [11])

    def test_c8_closed_ticket_stays_closed_and_untouched(self):
        closed = ticket(12, ["mason-building"], state="closed")
        self.assertEqual(S.building([closed]), [])

    def test_c8_unstarted_ticket_stays_ready(self):
        self.assertEqual(S.building([ticket(13)]), [])

    def test_c8_only_the_building_ones_among_many(self):
        issues = [ticket(11, ["mason-building"]), ticket(12, state="closed"), ticket(13),
                  ticket(14, ["mason-bench"]), ticket(15, ["mason-building"]),
                  issue(10, ["mason-blueprint"])]
        self.assertEqual(S.building(issues), [11, 15])

    def test_c8_a_pull_request_is_not_a_ticket(self):
        pr = {**ticket(16, ["mason-building"]), "pull_request": {}}
        self.assertEqual(S.building([pr]), [])


REPO = "faadiallop/foundations"
BEGAN = datetime.datetime(2026, 12, 24, 10, 0, tzinfo=datetime.timezone.utc)
SAID = "PRIVATE words of the lead"


def result(**more):
    return [{"type": "system", "subtype": "init"}, {"type": "assistant", "message": SAID},
            {"type": "result", "subtype": "success", "is_error": False, "num_turns": 42, "total_cost_usd": 3.456,
             "result": SAID, "modelUsage": {"claude-sonnet-5-6": {"costUSD": 3.456}},
             "permission_denials": [{"tool_name": "Bash", "tool_input": {"command": SAID}}] * 2, **more}]


class Build(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.temp = Path(folder.name)
        self.github = GitHub(REPO)
        self.github.blueprint(10)
        self.github.ticket(11)

    def run_script(self, script, minutes=0, event="workflow_dispatch", payload=None, **env):
        (self.temp / "event.json").write_text(json.dumps(payload or {}))
        env = {"REPO": REPO, "OWNER": OWNER, "BLUEPRINT": "#10", "GITHUB_RUN_ID": "501", "LEAD_MINUTES": "120",
               "RUNNER_TEMP": str(self.temp), "GITHUB_WORKSPACE": str(self.temp / "work"),
               "GITHUB_EVENT_NAME": event, "GITHUB_EVENT_PATH": str(self.temp / "event.json"),
               "GH_TOKEN": "workflow-token", "MASON_SIGNIN_FILE": "", **env}
        at = BEGAN + datetime.timedelta(minutes=minutes)
        with mock.patch.dict(os.environ, env), mock.patch.object(G, "gh", self.github), \
                mock.patch.object(R, "now", lambda: at):
            return script.main()

    def keep(self, messages):
        (self.temp / "claude-execution-output.json").write_text(json.dumps(messages))

    def record(self):
        found = R.read(self.github.comments.get(10, []))
        self.assertEqual(len(found), 1)
        return found[0]


class T228C20Record(Build):

    def lead(self, minutes=34, outcome="success", messages=None, status="success"):
        self.run_script(B)
        if messages:
            self.keep(messages)
        self.run_script(S, minutes=minutes, LEAD=outcome, STATUS=status)
        return self.record()

    def test_c20_the_record_stands_on_the_blueprint_before_the_lead_starts(self):
        self.run_script(B)
        record = self.record()
        self.assertEqual((record["run"], record["restart"], record["began"]), ("501", 0, "2026-12-24T10:00:00Z"))
        self.assertIsNone(record["how"])
        self.assertIsNone(record["ended"])

    def test_c20_a_kept_result_file_gives_the_ending_minutes_turns_cost_models_and_refused_calls(self):
        record = self.lead(messages=result())
        self.assertEqual((record["how"], record["minutes"], record["turns"], record["cost"], record["models"],
                          record["refused"]), ("by itself", 34, 42, 3.46, ["claude-sonnet-5-6"], 2))
        text = self.github.bodies(10)[0].split("<!--")[0]
        for shown in ("by itself", "34 minutes", "42 turns", "$3.46", "claude-sonnet-5-6", "2 calls refused"):
            self.assertIn(shown, text)

    def test_c20_with_no_result_file_the_ending_and_minutes_are_still_told_and_the_rest_is_not_known(self):
        record = self.lead(minutes=12, outcome="failure", status="failure")
        self.assertEqual((record["how"], record["minutes"]), ("error", 12))
        self.assertEqual((record["turns"], record["cost"], record["models"], record["refused"]), (None, None, [], None))
        self.assertIn("not known", self.github.bodies(10)[0])

    def test_c20_a_result_file_that_cannot_be_read_counts_as_none(self):
        self.run_script(B)
        (self.temp / "claude-execution-output.json").write_text('[{"type": "result", "num')
        self.run_script(S, minutes=5, LEAD="failure", STATUS="failure")
        self.assertEqual(self.record()["how"], "error")

    def test_c20_a_lead_that_failed_at_its_time_limit_was_cut_off(self):
        self.assertEqual(self.lead(minutes=121, outcome="failure", status="failure")["how"], "cut off")

    def test_c20_a_lead_that_met_the_building_cap_says_so_and_keeps_its_cost(self):
        record = self.lead(outcome="failure", status="failure",
                           messages=result(subtype="error_max_budget_usd", is_error=True))
        self.assertEqual((record["how"], record["cost"]), ("building cap", 3.46))

    def test_c20_a_result_that_is_an_error_is_an_error(self):
        self.assertEqual(self.lead(outcome="failure", messages=result(is_error=True))["how"], "error")

    def test_c20_a_cancelled_lead_is_cancelled(self):
        self.assertEqual(self.lead(outcome="cancelled", status="cancelled")["how"], "cancelled")

    def test_c20_a_lead_that_never_began_because_a_step_before_it_failed_is_an_error(self):
        self.assertEqual(self.lead(minutes=1, outcome="skipped", status="failure")["how"], "error")

    def test_c20_a_cost_of_zero_counts_as_none(self):
        self.assertIsNone(self.lead(messages=result(total_cost_usd=0))["cost"])

    def test_c20_it_tells_what_the_lead_finished(self):
        self.github.ticket(12)
        self.github.ticket(13)
        self.github.refs = {"mason/b10": "base", "mason/t13": "old"}
        self.run_script(B)
        self.github.ticket(11, state="closed", closed_at="2026-12-24T10:05:00Z")
        self.github.refs["mason/t13"] = "new"
        self.github.comment(10, "**Review 1**, 2026-12-24: no findings to mend.")
        self.github.pull("mason/b10")
        self.run_script(S, minutes=20, LEAD="success", STATUS="success")
        self.assertEqual(self.record()["finished"], {"closed": [11], "saved": [13], "reviews": 1, "ready": True})
        text = self.github.bodies(10)[0].split("<!--")[0]
        for shown in ("#11", "#13", "1 review", "pull request"):
            self.assertIn(shown, text)

    def test_c20_what_stood_before_the_lead_began_is_not_what_it_finished(self):
        self.github.ticket(12, state="closed", closed_at="2026-12-24T09:00:00Z")
        self.github.ticket(13, state="closed", closed_at="2026-12-24T10:05:00Z", reason="not_planned")
        self.github.ticket(14, 20, state="closed", closed_at="2026-12-24T10:05:00Z")
        self.github.refs = {"mason/b10": "base", "mason/t11": "old"}
        self.github.comment(10, "Review 1, 2026-12-24: one finding.", at="2026-12-24T09:30:00Z")
        self.github.comment(10, "Review 1 looks wrong to me", PERSON)
        self.github.pull("mason/b10")
        record = self.lead(messages=result())
        self.assertEqual(record["finished"], {"closed": [], "saved": [], "reviews": 0, "ready": False})

    def test_c20_a_branch_that_was_only_cut_holds_no_new_commit(self):
        self.github.refs = {"mason/b10": "base"}
        self.run_script(B)
        self.github.refs["mason/t11"] = "base"
        self.run_script(S, minutes=20, LEAD="success", STATUS="success")
        self.assertEqual(self.record()["finished"]["saved"], [])

    def test_c20_it_holds_nothing_the_lead_said_or_read(self):
        self.lead(messages=result(modelUsage={"claude-sonnet-5-6": {}, SAID: {}, "--> @faadiallop": {}}))
        self.assertNotIn("PRIVATE", self.github.bodies(10)[0])
        self.assertNotIn("@", self.github.bodies(10)[0])
        self.assertEqual(self.record()["models"], ["claude-sonnet-5-6"])


def git(folder, *args):
    named = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "init.defaultBranch=main"]
    return subprocess.run(["git", "-C", str(folder), *named, *args], check=True, capture_output=True, text=True).stdout.strip()


class T228C17SavesTheWork(Build):

    def setUp(self):
        super().setUp()
        self.github.ticket(11, labels=["mason-building"])
        self.home, self.work = self.temp / "server" / (REPO + ".git"), self.temp / "work"
        self.home.mkdir(parents=True)
        self.work.mkdir()
        git(self.home, "init", "-q", "--bare")
        git(self.home, "config", "http.receivepack", "true")
        git(self.work, "init", "-q")
        git(self.work, "remote", "add", "origin", str(self.home))
        git(self.work, "commit", "-q", "--allow-empty", "-m", "base")
        git(self.work, "push", "-q", "origin", "main", "main:refs/heads/mason/b10")
        git(self.work, "checkout", "-q", "-b", "mason/t11")
        self.server = Server(self.temp / "server")
        self.addCleanup(self.server.close)
        (self.temp / "sign-in").write_text("newest-sign-in\n")

    def build(self):
        git(self.work, "commit", "-q", "--allow-empty", "-m", "C1 passes")
        return git(self.work, "rev-parse", "HEAD")

    def stop(self, good=(), **env):
        self.server.good = set(good)
        self.run_script(B)
        said = io.StringIO()
        env = {"GITHUB_SERVER_URL": self.server.url, "MASON_SIGNIN_FILE": str(self.temp / "sign-in"),
               "no_proxy": "127.0.0.1", "LEAD": "failure", "STATUS": "failure", **env}
        with redirect_stdout(said), redirect_stderr(said):
            self.code = self.run_script(S, minutes=30, **env)
        return said.getvalue()

    def pushed(self):
        return git(self.home, "for-each-ref", "--format=%(objectname)", "refs/heads/mason/t11")

    def test_c17_a_ticket_left_building_goes_back_to_unstarted_with_no_bench_and_no_comment(self):
        self.stop()
        self.assertEqual(self.github.labels(11), {"mason-ticket"})
        self.assertEqual(self.github.bodies(11), [])

    def test_c17_what_the_builder_committed_is_pushed_on_the_tickets_branch_with_the_newest_sign_in(self):
        commit = self.build()
        self.stop(good=["newest-sign-in", "workflow-token"])
        self.assertEqual(self.pushed(), commit)
        self.assertEqual(set(self.server.asked), {"newest-sign-in"})
        self.assertEqual(self.record()["unsaved"], [])

    def test_c17_a_sign_in_that_no_longer_works_gives_way_to_the_workflows_own(self):
        commit = self.build()
        self.stop(good=["workflow-token"])
        self.assertEqual(self.pushed(), commit)
        self.assertEqual(self.record()["unsaved"], [])

    def test_c17_with_no_sign_in_file_the_workflows_own_is_used(self):
        commit = self.build()
        for name in ("", str(self.temp / "gone")):
            self.stop(good=["workflow-token"], MASON_SIGNIN_FILE=name)
            self.assertEqual(self.pushed(), commit)
        self.assertEqual(set(self.server.asked), {"workflow-token"})

    def test_c17_a_push_that_is_refused_is_named_in_the_record_and_the_ticket_still_goes_back(self):
        self.build()
        self.stop()
        self.assertEqual(self.pushed(), "")
        self.assertEqual(self.record()["unsaved"], ["mason/t11"])
        self.assertIn("mason/t11", self.github.bodies(10)[0].split("<!--")[0])
        self.assertEqual(self.github.labels(11), {"mason-ticket"})

    def test_c17_a_ticket_with_nothing_committed_pushes_nothing(self):
        self.stop(good=["workflow-token"])
        self.assertEqual(self.server.asked, [])
        self.assertEqual(self.pushed(), "")
        self.assertEqual(self.record()["unsaved"], [])

    def test_c17_the_push_runs_no_hook_and_follows_no_setting_left_in_the_work(self):
        commit = self.build()
        hook = self.work / ".git" / "hooks" / "pre-push"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\ntouch %s\n" % (self.temp / "ran"))
        hook.chmod(0o755)
        git(self.work, "config", "url.http://127.0.0.1:1/.insteadOf", self.server.url + "/")
        self.stop(good=["newest-sign-in"])
        self.assertEqual(self.pushed(), commit)
        self.assertFalse((self.temp / "ran").exists())

    def test_c17_no_sign_in_is_printed(self):
        self.build()
        said = self.stop()
        self.assertIn("mason/t11", said)
        self.assertNotIn("newest-sign-in", said)
        self.assertNotIn("workflow-token", said)

    def test_c17_a_ticket_that_cannot_be_put_back_fails_the_step_and_the_record_is_still_filled_in(self):
        self.github.refuse = lambda method, path: method == "DELETE"
        self.stop()
        self.assertEqual(self.code, 1)
        self.assertEqual(self.record()["how"], "error")


class T228C19BeforeTheWorkIsChosen(Build):

    def test_c19_a_ticket_still_marked_building_is_put_back_and_can_then_be_chosen(self):
        self.github.ticket(11, labels=["mason-building"])
        self.github.ticket(12, labels=["mason-building", "mason-bench"])
        self.assertIsNone(G.ready_work(list(self.github.issues.values()), []))
        self.assertEqual(self.run_script(S, BLUEPRINT="", GITHUB_RUN_ID="502"), 0)
        self.assertEqual(self.github.labels(11), {"mason-ticket"})
        self.assertEqual(self.github.labels(12), {"mason-ticket", "mason-bench"})
        self.assertEqual(G.ready_work(list(self.github.issues.values()), [])["blueprint"], 10)

    def test_c19_it_posts_nothing(self):
        self.github.ticket(11, labels=["mason-building"])
        self.run_script(S, BLUEPRINT="")
        self.assertEqual(self.github.comments, {})


if __name__ == "__main__":
    unittest.main()
