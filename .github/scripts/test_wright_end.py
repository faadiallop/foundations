"""Tests for wright_end.py. Run: python3 -I -B -m unittest discover -s .github/scripts -p test_wright_end.py"""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wright_end as E  # noqa: E402

OWNER = "faadiallop"
REPO = "faadiallop/foundations"


class Fakes:
    """Stands in for GitHub: records each start sent and each comment made."""

    def __init__(self, refuse=0):
        self.refuse = refuse  # how many starts GitHub refuses before it accepts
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
    """C12: when a run ends, a step with no agent starts the workflow again and signals waiting repos."""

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
            self.assertIn("WRIGHT_START_TOKEN", body)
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
    """C12: each start is a workflow dispatch of wright.yml on the target's default branch."""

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
        self.assertIn("repos/faadiallop/other/actions/workflows/wright.yml/dispatches", post)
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
        self.assertEqual(len(seen), 1)  # nothing was posted

    def test_c12_a_dispatch_github_refuses_is_a_refused_start(self):
        seen, call = self.calls(fail_post=True)
        with self.assertRaises(Exception):
            E.dispatch("faadiallop/other", None, call)


class FakeGitHub:
    """Stands in for `gh api` under the whole end step: serves this repo's issues and the other
    repo's blueprint, and records each dispatch."""

    def __init__(self, tickets, blueprint):
        self.tickets, self.blueprint = tickets, blueprint  # blueprint: an issue's fields, or None when unreadable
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
    return {"number": 11, "state": "open", "labels": [{"name": "wright-ticket"}],
            "body": "Blueprint: faadiallop/bootcamp#5\n\n## What to build\nx\n\n## Blocked by\n\nnone\n"}


class C12WorkInAnotherRepo(unittest.TestCase):
    """C12: the work still ready may be a ticket here whose blueprint is in another repo."""

    def end(self, blueprint):
        fake = FakeGitHub([waiting_ticket()], blueprint)
        env = {"REPO": REPO, "OWNER": OWNER, "SINCE": "", "WRIGHT_START_TOKEN": "token"}
        with mock.patch.dict(os.environ, env), mock.patch.object(E, "gh", fake), \
                mock.patch.object(E.G, "gh", fake):
            self.assertEqual(E.main(), 0)
        return fake

    START = "repos/%s/actions/workflows/wright.yml/dispatches" % REPO

    def test_c12_a_ticket_whose_blueprint_is_open_in_another_repo_starts_the_workflow_again_here(self):
        self.assertEqual(self.end({"state": "open", "labels": []}).posts, [self.START])

    def test_c12_a_ticket_whose_blueprint_is_closed_in_another_repo_starts_nothing(self):
        self.assertEqual(self.end({"state": "closed", "labels": []}).posts, [])

    def test_c12_a_ticket_whose_blueprint_is_on_the_bench_in_another_repo_starts_nothing(self):
        self.assertEqual(self.end({"state": "open", "labels": [{"name": "wright-bench"}]}).posts, [])

    def test_c12_a_ticket_whose_blueprint_cannot_be_read_starts_nothing(self):
        self.assertEqual(self.end(None).posts, [])


class C12Reading(unittest.TestCase):
    """C12: the signal goes to each repo named in a "Waited on by" comment."""

    def test_c12_waited_on_by_lines_name_the_waiting_issues(self):
        comments = ["Waited on by: faadiallop/other#7", "unrelated", "Waited on by: faadiallop/third#2\n"]
        self.assertEqual(E.waiters(comments), ["faadiallop/other#7", "faadiallop/third#2"])

    def test_c12_a_line_that_only_mentions_the_words_names_nobody(self):
        self.assertEqual(E.waiters(["He said Waited on by: nobody", "Waited on by: #7"]), [])


class C2SaysWhatItSent(unittest.TestCase):
    """C2: the end step prints one line for each start sent, each refused, and why it sent nothing."""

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
            self.assertIn("WRIGHT_START_TOKEN", line)

    def test_c3_no_line_holds_the_token_though_githubs_message_does(self):
        secret = "ghp_SECRETVALUE123"
        err = subprocess.CalledProcessError(1, ["gh", "api"], stderr="Bad credentials for %s" % secret)

        def refuse(*args, token=None):
            raise err
        import io
        from contextlib import redirect_stderr, redirect_stdout
        buf = io.StringIO()
        env = {"REPO": REPO, "OWNER": OWNER, "SINCE": "", "WRIGHT_START_TOKEN": secret}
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


if __name__ == "__main__":
    unittest.main()
