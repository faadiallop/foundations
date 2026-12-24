import contextlib
import http.server
import io
import json
import os
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mason_signin as K  # noqa: E402
from fake_git_server import Server  # noqa: E402

MINUTE = 60


class Over(Exception):
    pass


class Clock:

    def __init__(self, end):
        self.at, self.end = 0, end * MINUTE

    def __call__(self):
        return self.at

    def sleep(self, seconds):
        self.at += seconds
        if self.at >= self.end:
            self.at = self.end
            raise Over


class Standin:
    """Sign-ins made up here: "fresh-1" and so on, each with the minute it was asked for."""

    def __init__(self, clock, refuse=lambda minute: False):
        self.clock, self.refuse = clock, refuse
        self.asked, self.cancelled = [], []

    def minute(self):
        return self.clock() / MINUTE

    def fresh(self):
        self.asked.append(self.minute())
        answer = self.refuse(self.minute())
        if isinstance(answer, Exception):
            raise answer
        if answer:
            raise K.Refused("the exchange answered 401")
        return "fresh-%d" % len(self.asked)

    def check(self, token):
        pass

    def cancel(self, token):
        self.cancelled.append((token, self.minute()))
        return 204


class Case(unittest.TestCase):

    def setUp(self):
        self.temp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.temp, ignore_errors=True)
        self.folder = self.temp / "mason-signin"

    def store(self, first="first", server="https://github.com", gh="/usr/bin/gh"):
        return K.Store.made(str(self.folder), first, server, gh)

    def newest(self):
        return (self.folder / "newest").read_text().strip()


class Renewing(Case):

    def run_for(self, minutes, refuse=lambda minute: False, every=30, cancel_after=None):
        self.clock = Clock(minutes)
        self.service = Standin(self.clock, refuse)
        self.stopped, self.said, self.used = [], [], []
        store = self.store()
        use = store.use

        def seen(token):
            use(token)
            self.used.append((token, self.clock() / MINUTE))
        store.use = seen

        def stop_lead():
            self.stopped.append(self.clock() / MINUTE)
            return True
        with contextlib.suppress(Over):
            K.keep(self.service, store, "first", 0, every, cancel_after, stop_lead, self.clock, self.clock.sleep,
                   self.said.append)

    def test_c6_a_fresh_sign_in_is_the_newest_every_30_minutes_for_three_hours(self):
        self.run_for(179)
        self.assertEqual(self.used, [("fresh-%d" % n, 30 * n) for n in range(1, 6)])
        self.assertEqual(self.newest(), "fresh-5")
        self.assertEqual(self.stopped, [])

    def test_c6_the_old_one_is_left_alive_so_that_a_call_under_way_does_not_break(self):
        self.run_for(179)
        self.assertEqual(self.service.cancelled, [])

    def test_c6_in_the_live_test_each_old_one_is_cancelled_a_minute_after_the_renewal(self):
        self.run_for(10, every=3, cancel_after=1)
        self.assertEqual(self.used, [("fresh-1", 3), ("fresh-2", 6), ("fresh-3", 9)])
        self.assertEqual(self.service.cancelled, [("first", 4), ("fresh-1", 7)])

    def test_c8_a_sign_in_that_github_does_not_accept_yet_is_never_put_in_use(self):
        with mock.patch.object(Standin, "check", side_effect=[K.Refused("GitHub answered 401"), None]):
            self.run_for(40)
        self.assertEqual(self.used, [("fresh-2", 35)])

    def test_c8_the_same_sign_in_again_is_no_renewal(self):
        with mock.patch.object(Standin, "fresh", return_value="first"):
            self.run_for(60)
        self.assertEqual((self.used, self.stopped), ([], [50]))

    def test_c8_a_refused_renewal_is_tried_every_few_minutes_and_the_lead_goes_on_when_one_works(self):
        self.run_for(75, refuse=lambda minute: minute < 40)
        self.assertEqual(self.service.asked, [30, 35, 40, 70])
        self.assertEqual(self.used, [("fresh-3", 40), ("fresh-4", 70)])
        self.assertEqual(self.stopped, [])

    def test_c8_when_none_has_worked_ten_minutes_before_it_runs_out_the_lead_is_stopped_and_nothing_more_is_asked(self):
        self.run_for(180, refuse=lambda minute: True)
        self.assertEqual(self.service.asked, [30, 35, 40, 45])
        self.assertEqual(self.stopped, [50])

    def test_c8_the_hour_counts_from_the_last_renewal_that_worked(self):
        self.run_for(180, refuse=lambda minute: minute > 60)
        self.assertEqual(self.stopped, [110])

    def test_c8_an_error_of_any_kind_counts_as_a_refusal(self):
        self.run_for(180, refuse=lambda minute: ValueError("fresh-9 is in this text"))
        self.assertEqual(self.stopped, [50])
        self.assertNotIn("fresh-9", "\n".join(self.said))

    def test_c8_a_lead_that_is_not_found_is_looked_for_again(self):
        found = iter([False, False, True])
        clock = Clock(180)
        K.keep(Standin(clock, lambda minute: True), self.store(), "first", 0, 30, None, lambda: next(found), clock,
               clock.sleep, lambda line: None)
        self.assertLess(clock(), 60 * MINUTE)
        self.assertEqual(list(found), [])


def git(folder, *args, **env):
    named = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "init.defaultBranch=main"]
    return subprocess.run(["git", "-C", str(folder), *named, *args], check=True, capture_output=True, text=True,
                          env={**os.environ, "no_proxy": "127.0.0.1", "GIT_TERMINAL_PROMPT": "0", **env}).stdout.strip()


class GitUsesTheNewest(Case):

    def setUp(self):
        super().setUp()
        self.server = Server(self.temp / "server")
        self.addCleanup(self.server.close)
        self.home, self.work = self.temp / "server" / "o" / "r.git", self.temp / "work"
        self.home.mkdir(parents=True)
        self.work.mkdir()
        git(self.home, "init", "-q", "--bare")
        git(self.home, "config", "http.receivepack", "true")
        git(self.work, "init", "-q")
        git(self.work, "commit", "-q", "--allow-empty", "-m", "base")
        git(self.work, "push", "-q", str(self.home), "main")
        self.kept = self.store(server=self.server.url)
        git(self.work, "remote", "add", "origin", self.address("first"))
        for token in ("second", "third"):
            self.kept.add(token)
            self.kept.use(token)
        self.server.good = {"third"}
        self.env = {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "include.path",
                    "GIT_CONFIG_VALUE_0": self.kept.path("git.conf"), "GH_TOKEN": "first"}

    def address(self, token):
        return self.server.url.replace("//", "//x-access-token:%s@" % token) + "/o/r.git"

    def push(self, folder, branch):
        git(folder, "commit", "-q", "--allow-empty", "-m", branch)
        git(folder, "push", "-q", "origin", "HEAD:refs/heads/" + branch, **self.env)
        self.assertEqual(git(self.home, "rev-parse", branch), git(folder, "rev-parse", "HEAD"))
        self.assertEqual(set(self.server.asked), {"third"})

    def test_c6_through_an_origin_that_still_names_the_first_one(self):
        self.push(self.work, "mason/t11")

    def test_c6_in_a_worktree(self):
        git(self.work, "worktree", "add", "-q", str(self.temp / "tree"))
        self.push(self.temp / "tree", "mason/t12")

    def test_c6_in_a_clone_made_with_any_earlier_sign_in_or_none(self):
        for n, address in enumerate((self.address("first"), self.address("second"), self.server.url + "/o/r.git")):
            clone = self.temp / ("clone%d" % n)
            git(self.temp, "clone", "-q", address, str(clone), **self.env)
            self.push(clone, "mason/t%d" % (20 + n))

    def test_c6_where_gh_was_set_up_as_gits_helper(self):
        old = "!f() { echo username=x-access-token; echo password=first; }; f"
        git(self.work, "config", "credential.%s.helper" % self.server.url, old)
        self.push(self.work, "mason/t13")

    def test_c6_an_address_with_another_token_keeps_it(self):
        self.server.good = {"by-hand"}
        git(self.temp, "ls-remote", self.address("by-hand"), **self.env)
        self.assertEqual(set(self.server.asked), {"by-hand"})


class GhUsesTheNewest(Case):

    def setUp(self):
        super().setUp()
        gh = self.temp / "gh"
        gh.write_text('#!/bin/sh\necho "${GH_TOKEN-none} ${GITHUB_TOKEN-none} $*"\n')
        gh.chmod(0o755)
        kept = self.store(gh=str(gh))
        kept.add("second")
        kept.use("second")

    def gh(self, *args, **env):
        path = "%s:%s" % (self.folder / "bin", os.environ["PATH"])
        return subprocess.run(["gh", *args], env={"PATH": path, **env}, check=True, capture_output=True,
                              text=True).stdout.strip()

    def test_c6_the_leads_old_one_is_replaced_by_the_newest(self):
        self.assertEqual(self.gh("api", "a b", GH_TOKEN="first", GITHUB_TOKEN="first"), "second second api a b")

    def test_c6_the_owners_start_token_still_goes_out(self):
        self.assertEqual(self.gh("api", "x", GH_TOKEN="owners-start-token", GITHUB_TOKEN="first"),
                         "owners-start-token second api x")

    def test_c6_so_does_any_other_token_set_by_hand_and_none_is_added(self):
        self.assertEqual(self.gh("x", GITHUB_TOKEN="by-hand"), "none by-hand x")
        self.assertEqual(self.gh("x"), "none none x")

    def test_c6_once_the_folder_is_empty_the_call_goes_out_as_it_came(self):
        for name in ("newest", "all"):
            (self.folder / name).unlink()
        self.assertEqual(self.gh("x", GH_TOKEN="first"), "first none x")


class StoppingTheLead(Case):

    def lead(self, script):
        path = self.temp / "claude"
        path.write_text("#!/bin/sh\n" + script)
        path.chmod(0o755)
        lead = subprocess.Popen([str(path), "-p"], stdout=subprocess.PIPE, text=True)
        self.addCleanup(lead.stdout.close)
        self.addCleanup(lead.wait)
        self.addCleanup(lead.kill)
        return path, lead, int(lead.stdout.readline())

    def test_c8_claude_code_and_what_it_started_are_stopped_and_nothing_else(self):
        for script in ("sleep 60 & echo $!; wait", "trap '' TERM; sleep 60 & echo $!; wait; sleep 60"):
            path, lead, child = self.lead(script)
            other = subprocess.Popen(["sleep", "60"])
            self.addCleanup(other.wait)
            self.addCleanup(other.kill)
            self.assertTrue(K.stop_lead(str(path), sleep=lambda seconds: time.sleep(0.002)))
            self.assertLess(lead.wait(5), 0)
            self.assertNotIn(child, K.processes())
            self.assertIsNone(other.poll())

    def test_c8_it_says_when_there_is_no_lead_to_stop(self):
        self.assertFalse(K.stop_lead(str(self.temp / "claude")))


class Service(http.server.ThreadingHTTPServer):
    """GitHub's identity service, the exchange and GitHub's API, in one."""

    def __init__(self):
        self.made, self.alive, self.calls, self.refuse = [], set(), [], set()
        super().__init__(("127.0.0.1", 0), Answers)
        self.url = "http://127.0.0.1:%d" % self.server_port
        threading.Thread(target=self.serve_forever, args=(0.01,), daemon=True).start()

    def close(self):
        self.shutdown()
        self.server_close()


class Answers(http.server.BaseHTTPRequestHandler):

    def log_message(self, *args):
        pass

    def answer(self):
        s, token = self.server, (self.headers.get("Authorization") or "").replace("Bearer ", "")
        what = "%s %s" % (self.command, self.path)
        s.calls.append(what)
        status, data = 404, {}
        if any(what.startswith(r) for r in s.refuse):
            status = 503
        elif what == "GET /identity?v=1&audience=claude-code-github-action":
            status, data = (200, {"value": "an-identity"}) if token == "may-ask" else (401, {})
        elif what == "POST /exchange":
            if token == "an-identity":
                s.made.append("ghs_%d" % (len(s.made) + 1))
                s.alive.add(s.made[-1])
                status, data = 200, {"token": s.made[-1]}
        elif what == "GET /repos/o/r":
            status = 200 if token in s.alive else 401
        elif what == "DELETE /installation/token":
            status = 204 if token in s.alive else 401
            s.alive.discard(token)
        out = b"" if status == 204 else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    do_GET = do_POST = do_DELETE = answer


class BesideTheLead(Case):

    def setUp(self):
        super().setUp()
        self.service = Service()
        self.addCleanup(self.service.close)
        self.env = {"RUNNER_TEMP": str(self.temp), "GITHUB_OUTPUT": str(self.temp / "output"),
                    "GITHUB_PATH": str(self.temp / "path"), "GITHUB_REPOSITORY": "o/r", "GITHUB_API_URL": self.service.url,
                    "GITHUB_SERVER_URL": "https://github.com", "no_proxy": "127.0.0.1", "NO_PROXY": "127.0.0.1",
                    "ACTIONS_ID_TOKEN_REQUEST_URL": self.service.url + "/identity?v=1",
                    "ACTIONS_ID_TOKEN_REQUEST_TOKEN": "may-ask"}
        self.addCleanup(self.kill)

    def kill(self):
        for pid in K.renewing(str(self.folder)):
            os.kill(pid, signal.SIGKILL)

    def program(self, *args):
        """Run as a step runs it: to its end, and until all that holds its output has let go."""
        call = "import sys; sys.path.insert(0, %r); import mason_signin as K; K.EXCHANGE = %r; sys.exit(K.main(%r, sleep=lambda s: None))" % (
            str(Path(K.__file__).parent), self.service.url + "/exchange", list(args))
        ran = subprocess.run([sys.executable, "-I", "-B", "-c", call], env={**os.environ, **self.env}, capture_output=True,
                             text=True, timeout=20)
        return ran.returncode, ran.stdout + ran.stderr

    def start(self, *more):
        return self.program("start", "--claude", str(self.temp / "claude"), "--every", "30", *more)

    def outputs(self):
        return dict(line.split("=", 1) for line in (self.temp / "output").read_text().splitlines())

    def unmasked(self, said):
        return [line for line in said.splitlines() if not line.startswith("::add-mask::")]

    def test_c6_it_hands_the_first_sign_in_on_and_goes_on_beside_the_lead(self):
        code, _ = self.start()
        self.assertEqual(code, 0)
        self.assertEqual(self.outputs(), {"token": "ghs_1", "git": str(self.folder / "git.conf"),
                                          "file": str(self.folder / "newest")})
        self.assertEqual((self.temp / "path").read_text(), "%s\n" % (self.folder / "bin"))
        self.assertEqual(self.newest(), "ghs_1")
        self.assertEqual(len(K.renewing(str(self.folder))), 1)


if __name__ == "__main__":
    unittest.main()
