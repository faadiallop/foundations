#!/usr/bin/env python3
"""The end step of Wright's queue workflow. A plain script: no agent, no model call.

  python3 -I wright_end.py

Runs when the agent's step has ended, whatever its result. Reads the owner from OWNER,
the repository from REPO, the time the run began from SINCE (UTC, ISO 8601), and the
owner's start token from WRIGHT_START_TOKEN (empty when the secret is missing). Reads
the repository through `gh api`, and does two things:

  - starts the workflow again in this repository when more work is ready;
  - for each issue closed since SINCE that carries a comment "Waited on by: owner/repo#N",
    starts the repository named: a workflow dispatch of its wright.yml on its default branch,
    with the issue that closed (owner/repo#N) as the input "closed".

Both starts are workflow dispatches (the same-repo restart carries no input), sent with the
start token, which holds one permission, Actions: read and write, so that the gate sees the
owner's hand. The default branch of the target is read from the API; a failure to read it is
a refused start. Without
the token no start is sent: each issue with a waiting repo says so, and the blueprint with
more work says its next build was not started, naming the owner. A start GitHub refuses
is tried three times; if it still fails, the step says so on the blueprint's issue and
names the owner. The step always passes.
"""

import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wright_gate as G  # noqa: E402

WAITED = re.compile(r"^Waited on by:\s*([\w.-]+/[\w.-]+)#(\d+)\s*$", re.M)
ATTEMPTS = 3
PAUSE = 5  # seconds between attempts


def waiters(comments):
    """The issues, as owner/repo#N, that "Waited on by:" lines in the comments name."""
    return ["%s#%s" % m for text in comments for m in WAITED.findall(text or "")]


def log(line):
    print(line, file=sys.stderr)


def start(target, closed, send, sleep, say=log):
    """Sends a start, trying up to three times. True when GitHub accepted it. say gets one line."""
    what = "the closed issue %s" % closed if closed else "no closed issue"
    reason = ""
    for attempt in range(ATTEMPTS):
        try:
            send(target, closed)
            say("end: sent a start to %s, carrying %s" % (target, what))
            return True
        except Exception as e:  # GitHub refused it: try again
            reason = " ".join((getattr(e, "stderr", None) or str(e)).split())
            if attempt + 1 < ATTEMPTS:
                sleep(PAUSE)
    say("end: GitHub refused the start to %s, carrying %s: %s" % (target, what, reason))
    return False


def finish(repo, owner, closed, ready, has_token, send, comment, sleep=time.sleep, say=log):
    """Ends a run. closed is [{number, blueprint, waiters}] for the issues the run closed;
    ready is the number of a blueprint with more work, or None. send(target, closed)
    starts a repo (closed is owner/repo#N for a start signal, None for a restart) and raises when GitHub refuses; comment(number, body) writes on an issue; say(line) writes to the log."""
    attempted = False
    notify = "@%s: " % owner
    for issue in closed:
        if not issue["waiters"]:
            continue
        if not has_token:
            repos = ", ".join(sorted({ref.split("#")[0] for ref in issue["waiters"]}))
            attempted = True
            say("end: sent nothing for #%d: no WRIGHT_START_TOKEN, so %s was not started" % (issue["number"], repos))
            comment(issue["number"], notify + "this issue closed, but %s was not started, since this repository has no "
                    "Actions secret `WRIGHT_START_TOKEN`. Add the secret, then start it by hand." % repos)
            continue
        for ref in issue["waiters"]:
            target = ref.split("#")[0]
            attempted = True
            if not start(target, "%s#%d" % (repo, issue["number"]), send, sleep, say):
                comment(issue["blueprint"], notify + "the next build in %s was not started: GitHub refused the start "
                        "signal for #%d three times. Start it by hand." % (target, issue["number"]))
    if ready is not None:
        attempted = True
        if not has_token:
            say("end: sent nothing for the next build in %s: no WRIGHT_START_TOKEN" % repo)
            comment(ready, notify + "more work is ready, but the next build was not started, since this repository has "
                    "no Actions secret `WRIGHT_START_TOKEN`. Add the secret, then start the workflow by hand.")
        elif not start(repo, None, send, sleep, say):
            comment(ready, notify + "the next build was not started: GitHub refused the start three times. "
                    "Start the workflow by hand.")
    if not attempted:
        say("end: sent nothing: no issue closed in this run has a waiting repo, and no more work is ready")
    return 0


def gh(*args, token=None):
    env = dict(os.environ, GH_TOKEN=token) if token else None
    return subprocess.run(["gh", "api", *args], check=True, capture_output=True, text=True, env=env).stdout


def dispatch(target, closed, call):
    """Starts wright.yml in target, on the default branch read from the API. closed, when
    given, is the input of the dispatch. call(*args) runs `gh api` with the start token and
    raises when it fails, so a branch that cannot be read is a refused start."""
    branch = json.loads(call("repos/%s" % target))["default_branch"]
    args = ["-X", "POST", "repos/%s/actions/workflows/wright.yml/dispatches" % target, "-f", "ref=" + branch]
    if closed:
        args += ["-f", "inputs[closed]=" + closed]
    call(*args)


def main():
    repo, owner = os.environ["REPO"], os.environ["OWNER"]
    since, token = os.environ.get("SINCE", ""), os.environ.get("WRIGHT_START_TOKEN", "")
    issues = G.pages("repos/%s/issues?state=all&per_page=100" % repo)
    pulls = G.pages("repos/%s/pulls?state=all&per_page=100" % repo)
    closed = []
    for i in issues:
        if "pull_request" in i or i["state"] != "closed" or not since or (i.get("closed_at") or "") < since:
            continue
        found = waiters([c["body"] for c in G.pages("repos/%s/issues/%d/comments?per_page=100" % (repo, i["number"]))])
        match = G.OF_BLUEPRINT.search(i.get("body") or "")
        closed.append({"number": i["number"], "blueprint": int(match.group(1)) if match else i["number"],
                       "waiters": found})
    remote = {k.lower(): v for k, v in G.read_other_repos(issues).items()}
    work = G.ready_work(issues, pulls, lambda ref: remote.get(ref) == "closed", G.read_blueprints(issues))
    ready = work["number"] if work else None  # the issue here to write on

    def send(target, closed):
        dispatch(target, closed, lambda *args: gh(*args, token=token))

    def comment(number, body):
        gh("-X", "POST", "repos/%s/issues/%d/comments" % (repo, number), "-f", "body=" + body)

    def say(line):
        log(line.replace(token, "***") if token else line)

    return finish(repo, owner, closed, ready, bool(token), send, comment, say=say)


if __name__ == "__main__":
    sys.exit(main())
