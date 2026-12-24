#!/usr/bin/env python3
"""Keep the lead's GitHub sign-in good for as long as the lead works.

  mason_signin.py start --claude PATH --every MINUTES [--cancel-old-after MINUTES]
  mason_signin.py renew FOLDER
  mason_signin.py close

`start` gets the first sign-in as anthropics/claude-code-action gets its own (src/github/token.ts at d305b0f), sets git
and gh up to use the newest one, and leaves `renew` running beside the lead. `close`, once the lead's work is saved, ends
`renew`, cancels every sign-in and shows what `renew` logged. A sign-in is printed only to have GitHub hide it.
"""
import argparse
import http.client
import json
import os
import shlex
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

EXCHANGE = "https://api.anthropic.com/api/github/github-app-token-exchange"
AUDIENCE = "claude-code-github-action"
MINUTE = 60
LIFE = 60 * MINUTE
SPARE = 10 * MINUTE
RETRY = 5 * MINUTE
LOOK_AGAIN = 15
FIRST_WAITS = (5, 15, 30)
CANCEL_WAITS = (2, 5)

GIT = """[url "{server}/"]
	insteadOf = {first}
[credential "{server}"]
	helper =
	helper = {helper}
[include]
	path = later.conf
"""
HELPER = """#!/bin/sh
[ "$1" = get ] && IFS= read -r newest < {newest} || exit 0
echo username=x-access-token
printf 'password=%s\\n' "$newest"
"""
GH = """#!/bin/sh
leads() {{
  while IFS= read -r known; do [ "$known" = "$1" ] && return 0; done < {every}
  return 1
}} 2>/dev/null
if IFS= read -r newest < {newest}; then
  if [ -n "$GH_TOKEN" ] && leads "$GH_TOKEN"; then export GH_TOKEN="$newest"; fi
  if [ -n "$GITHUB_TOKEN" ] && leads "$GITHUB_TOKEN"; then export GITHUB_TOKEN="$newest"; fi
fi 2>/dev/null
exec {gh} "$@"
"""


class Refused(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Service:

    def __init__(self, identity_url, identity_token, repo, api, exchange):
        self.identity_url, self.identity_token, self.repo = identity_url, identity_token, repo
        self.api, self.exchange = api, exchange

    def call(self, method, url, token, wait=30):
        headers = {"Authorization": "Bearer " + token, "Accept": "application/json", "User-Agent": "mason-signin"}
        asked = urllib.request.Request(url, headers=headers, method=method)
        try:
            with urllib.request.build_opener(NoRedirect).open(asked, timeout=wait) as reply:
                return reply.status, json.loads(reply.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, {}
        except (OSError, ValueError, http.client.HTTPException) as e:
            return type(e).__name__, {}

    def fresh(self):
        url = "%s&audience=%s" % (self.identity_url, urllib.parse.quote(AUDIENCE))
        status, found = self.call("GET", url, self.identity_token)
        if status != 200 or not found.get("value"):
            raise Refused("GitHub's identity service answered %s" % status)
        status, found = self.call("POST", self.exchange, found["value"])
        token = found.get("token") or found.get("app_token")
        if status != 200 or not token:
            raise Refused("the exchange answered %s" % status)
        return token

    def check(self, token):
        status, _ = self.call("GET", "%s/repos/%s" % (self.api, self.repo), token)
        if status != 200:
            raise Refused("GitHub answered %s to it" % status)

    def cancel(self, token):
        return self.call("DELETE", self.api + "/installation/token", token, wait=10)[0]


class Store:
    """The folder that git, gh and the stop script read. "newest" holds the sign-in in use, "all" every one that was got."""

    def __init__(self, folder):
        self.folder = folder

    def path(self, name):
        return os.path.join(self.folder, name)

    def write(self, name, text, mode=0o600):
        new = self.path(name + ".new")
        with open(os.open(new, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode), "w") as f:
            f.write(text)
        os.replace(new, self.path(name))

    @classmethod
    def made(cls, folder, server, gh):
        shutil.rmtree(folder, ignore_errors=True)
        os.makedirs(folder, mode=0o700)
        store = cls(folder)
        os.mkdir(store.path("bin"), mode=0o700)
        newest, every = (shlex.quote(store.path(name)) for name in ("newest", "all"))
        store.write("server", server)
        store.write("git-signin", HELPER.format(newest=newest), 0o700)
        store.write("bin/gh", GH.format(newest=newest, every=every, gh=shlex.quote(gh)), 0o700)
        return store

    def server(self):
        with open(self.path("server")) as f:
            return f.read()

    def address(self, token):
        return self.server().replace("://", "://x-access-token:%s@" % token) + "/"

    def all(self):
        try:
            with open(self.path("all")) as f:
                return f.read().split()
        except OSError:
            return []

    def add(self, token):
        every = self.all() + [token]
        self.write("all", "".join(t + "\n" for t in every))
        if every[1:]:
            self.write("later.conf", '[url "%s/"]\n' % self.server() + "".join(
                "\tinsteadOf = %s\n" % self.address(t) for t in every[1:]))

    def begin(self, first):
        self.write("git.conf", GIT.format(server=self.server(), first=self.address(first), helper=self.path("git-signin")))

    def use(self, token):
        self.write("newest", token + "\n")


def renewed(service, store, current):
    token = service.fresh()
    if token == current:
        raise Refused("the exchange gave the one in use again")
    store.add(token)
    service.check(token)
    store.use(token)
    return token


def why(error):
    return str(error) if isinstance(error, Refused) else type(error).__name__


def keep(service, store, current, got, every, cancel_after, stop_lead, clock, sleep, say):
    """Renew the sign-in `current`, asked for at `got`, every `every` minutes, until something ends this program. When no
    renewal has worked SPARE before it runs out, stop the lead."""
    while True:
        sleep(max(0, got + every * MINUTE - clock()))
        last, fresh = got + LIFE - SPARE, None
        while fresh is None:
            asked = clock()
            if asked >= last:
                say("no renewal worked, and the sign-in in use runs out within %d minutes: stopping the lead" % (
                    SPARE / MINUTE))
                while not stop_lead():
                    sleep(LOOK_AGAIN)
                say("the lead was stopped")
                return
            try:
                fresh = renewed(service, store, current)
            except Exception as e:
                say("a fresh sign-in was refused: %s" % why(e))
                sleep(max(0, min(RETRY, last - clock())))
        old, current, got = current, fresh, asked
        say("a fresh sign-in is in use")
        if cancel_after is not None:
            sleep(cancel_after * MINUTE)
            say("the old sign-in was cancelled: GitHub answered %s" % service.cancel(old))


def processes():
    found = {}
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            with open("/proc/%s/stat" % pid) as f:
                parent = int(f.read().rpartition(")")[2].split()[1])
            with open("/proc/%s/cmdline" % pid) as f:
                words = f.read().split("\0")[:-1]
        except (OSError, ValueError):
            continue
        if words:
            found[int(pid)] = (parent, words)
    return found


def under(pids, running):
    found = {pid for pid in pids if pid in running}
    while more := {pid for pid, (parent, _) in running.items() if parent in found} - found:
        found |= more
    return found


def signal_all(pids, name):
    for pid in pids:
        try:
            os.kill(pid, name)
        except ProcessLookupError:
            pass


def stop_lead(claude, sleep=time.sleep):
    """Stop Claude Code and all it started, with ten seconds to end by itself. False when it is not running."""
    running = processes()
    lead = {pid for pid, (_, words) in running.items() if claude in words[:2]}
    started = under(lead, running)
    signal_all(lead, signal.SIGTERM)
    for _ in range(20):
        running = processes()
        started |= under(started, running)
        if not lead & running.keys():
            break
        sleep(0.5)
    signal_all(started & processes().keys(), signal.SIGKILL)
    return bool(lead)


def renewing(folder):
    return [pid for pid, (_, words) in processes().items() if words[-2:] == ["renew", folder]]


def first_sign_in(service, store, sleep):
    for wait in (*FIRST_WAITS, None):
        try:
            return renewed(service, store, None)
        except Refused as e:
            print("signin: the first sign-in was refused: %s" % e, flush=True)
            if wait is None:
                raise
            sleep(wait)


def mask(tokens):
    for token in tokens:
        print("::add-mask::" + token, flush=True)


def start(folder, claude, every, cancel_after, sleep):
    env, asked = os.environ, time.monotonic()
    service = Service(env["ACTIONS_ID_TOKEN_REQUEST_URL"], env["ACTIONS_ID_TOKEN_REQUEST_TOKEN"], env["GITHUB_REPOSITORY"],
                      env.get("GITHUB_API_URL", "https://api.github.com"), EXCHANGE)
    store = Store.made(folder, env.get("GITHUB_SERVER_URL", "https://github.com"), shutil.which("gh") or "gh")
    try:
        first = first_sign_in(service, store, sleep)
    except Refused:
        print("::error::The lead got no GitHub sign-in, so it was not started.")
        return 1
    finally:
        mask(store.all())
    store.begin(first)
    given = {"service": vars(service), "current": first, "got": asked, "every": every, "cancel_after": cancel_after,
             "claude": claude}
    with open(store.path("log"), "w") as log:
        beside = subprocess.Popen(
            [sys.executable, "-I", os.path.abspath(__file__), "renew", folder], stdin=subprocess.PIPE, stdout=log,
            stderr=log, start_new_session=True, env={k: v for k, v in env.items() if not k.startswith("ACTIONS_")})
    beside.stdin.write(json.dumps(given).encode())
    beside.stdin.close()
    with open(env["GITHUB_PATH"], "a") as f:
        f.write(store.path("bin") + "\n")
    with open(env["GITHUB_OUTPUT"], "a") as f:
        f.write("token=%s\ngit=%s\nfile=%s\n" % (first, store.path("git.conf"), store.path("newest")))
    print("signin: the lead has its first sign-in; a fresh one is asked for every %d minutes" % every)
    return 0


def sleep_until_closed(seconds):
    if signal.sigtimedwait({signal.SIGTERM}, seconds):
        sys.exit(0)


def renew(folder):
    signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM})
    given = json.load(sys.stdin)
    keep(Service(**given["service"]), Store(folder), given["current"], given["got"], given["every"],
         given["cancel_after"], lambda: stop_lead(given["claude"]), time.monotonic, sleep_until_closed,
         lambda line: print(time.strftime("%H:%M:%S"), line, flush=True))
    return 0


def end_renewing(folder, sleep):
    beside = renewing(folder)
    signal_all(beside, signal.SIGTERM)
    for _ in range(200):
        if not renewing(folder):
            return
        sleep(0.5)
    signal_all(beside, signal.SIGKILL)


def cancelled(service, token, sleep):
    for wait in CANCEL_WAITS:
        if service.cancel(token) in (204, 401):
            return True
        sleep(wait)
    return service.cancel(token) in (204, 401)


def close(folder, sleep):
    end_renewing(folder, sleep)
    store = Store(folder)
    got = store.all()
    mask(got)
    service = Service(None, None, None, os.environ.get("GITHUB_API_URL", "https://api.github.com"), None)
    alive = [token for token in got if not cancelled(service, token, sleep)]
    try:
        with open(store.path("log"), errors="replace") as f:
            for line in f:
                for token in got:
                    line = line.replace(token, "***")
                print("signin: " + line.rstrip())
    except OSError:
        pass
    print("signin: of the lead's %d sign-ins, %d are cancelled or had run out" % (len(got), len(got) - len(alive)))
    if alive:
        print("::warning::GitHub did not cancel %d of the lead's sign-ins. Each runs out within an hour." % len(alive))
    shutil.rmtree(folder, ignore_errors=True)
    return 0


def main(argv, sleep=time.sleep):
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    does = parser.add_subparsers(dest="does", required=True)
    starting = does.add_parser("start")
    starting.add_argument("--claude", required=True)
    starting.add_argument("--every", type=int, required=True, choices=range(1, 46), metavar="1-45")
    starting.add_argument("--cancel-old-after", type=int, metavar="MINUTES")
    does.add_parser("renew").add_argument("folder")
    does.add_parser("close")
    given = parser.parse_args(argv)
    if given.does == "renew":
        return renew(given.folder)
    folder = os.path.join(os.environ["RUNNER_TEMP"], "mason-signin")
    if given.does == "close":
        return close(folder, sleep)
    return start(folder, given.claude, given.every, given.cancel_old_after, sleep)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
