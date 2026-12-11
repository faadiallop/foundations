#!/usr/bin/env python3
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
PAUSE_SECONDS = 5


def waiters(comments):
    return ["%s#%s" % m for text in comments for m in WAITED.findall(text or "")]


def start(target, closed, send, sleep):
    for attempt in range(ATTEMPTS):
        try:
            send(target, closed)
            return True
        except Exception:
            if attempt + 1 < ATTEMPTS:
                sleep(PAUSE_SECONDS)
    return False


def finish(repo, owner, closed, ready, has_token, send, comment, sleep=time.sleep):
    notify = "@%s: " % owner
    for issue in closed:
        if not issue["waiters"]:
            continue
        if not has_token:
            repos = ", ".join(sorted({ref.split("#")[0] for ref in issue["waiters"]}))
            comment(issue["number"], notify + "this issue closed, but %s was not started, since this repository has no "
                    "Actions secret `WRIGHT_START_TOKEN`. Add the secret, then start it by hand." % repos)
            continue
        for ref in issue["waiters"]:
            target = ref.split("#")[0]
            if not start(target, "%s#%d" % (repo, issue["number"]), send, sleep):
                comment(issue["blueprint"], notify + "the next build in %s was not started: GitHub refused the start "
                        "signal for #%d three times. Start it by hand." % (target, issue["number"]))
    if ready is not None:
        if not has_token:
            comment(ready, notify + "more work is ready, but the next build was not started, since this repository has "
                    "no Actions secret `WRIGHT_START_TOKEN`. Add the secret, then start the workflow by hand.")
        elif not start(repo, None, send, sleep):
            comment(ready, notify + "the next build was not started: GitHub refused the start three times. "
                    "Start the workflow by hand.")
    return 0


def gh(*args, token=None):
    env = dict(os.environ, GH_TOKEN=token) if token else None
    return subprocess.run(["gh", "api", *args], check=True, capture_output=True, text=True, env=env).stdout


def dispatch(target, closed, call):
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
    ready = work["number"] if work else None

    def send(target, closed):
        dispatch(target, closed, lambda *args: gh(*args, token=token))

    def comment(number, body):
        gh("-X", "POST", "repos/%s/issues/%d/comments" % (repo, number), "-f", "body=" + body)

    return finish(repo, owner, closed, ready, bool(token), send, comment)


if __name__ == "__main__":
    sys.exit(main())
