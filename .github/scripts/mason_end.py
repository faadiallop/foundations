#!/usr/bin/env python3
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mason_gate as G  # noqa: E402
import mason_record as R  # noqa: E402

WAITED = re.compile(r"^Waited on by:\s*([\w.-]+/[\w.-]+)#(\d+)\s*$", re.M)
ATTEMPTS = 3
PAUSE_SECONDS = 5


def waiters(comments):
    return ["%s#%s" % m for text in comments for m in WAITED.findall(text or "")]


def log(line):
    print(line, file=sys.stderr)


def start(target, closed, send, sleep, say=log):
    what = "the closed issue %s" % closed if closed else "no closed issue"
    reason = ""
    for attempt in range(ATTEMPTS):
        try:
            send(target, closed)
            say("end: sent a start to %s, carrying %s" % (target, what))
            return True
        except Exception as e:
            reason = " ".join((getattr(e, "stderr", None) or str(e)).split())
            if attempt + 1 < ATTEMPTS:
                sleep(PAUSE_SECONDS)
    say("end: GitHub refused the start to %s, carrying %s: %s" % (target, what, reason))
    return False


def finish(repo, owner, closed, ready, has_token, send, comment, sleep=time.sleep, say=log):
    attempted = False
    notify = "@%s: " % owner
    for issue in closed:
        if not issue["waiters"]:
            continue
        if not has_token:
            repos = ", ".join(sorted({ref.split("#")[0] for ref in issue["waiters"]}))
            attempted = True
            say("end: sent nothing for #%d: no MASON_START_TOKEN, so %s was not started" % (issue["number"], repos))
            comment(issue["number"], notify + "this issue closed, but %s was not started, since this repository has no "
                    "Actions secret `MASON_START_TOKEN`. Add the secret, then start it by hand." % repos)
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
            say("end: sent nothing for the next build in %s: no MASON_START_TOKEN" % repo)
            comment(ready, notify + "more work is ready, but the next build was not started, since this repository has "
                    "no Actions secret `MASON_START_TOKEN`. Add the secret, then start the workflow by hand.")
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
    branch = json.loads(call("repos/%s" % target))["default_branch"]
    args = ["-X", "POST", "repos/%s/actions/workflows/mason.yml/dispatches" % target, "-f", "ref=" + branch]
    if closed:
        args += ["-f", "inputs[closed]=" + closed]
    call(*args)


WHY = {
    "cancelled": "the build was cancelled while its lead was at work",
    "restarts": "the third restart ended with work left",
    "nothing": "the last restart finished nothing new",
}


def benched_because(why):
    return ("%s, so no lead follows by itself. What is done is saved; the record above says how the last lead ended. "
            "Take `%s` off this issue to start the build again, with three restarts anew." % (WHY[why], G.BENCH))


def decide(blueprint, record, issues, pulls, elsewhere_closed):
    if record["how"] == "cancelled":
        return {"restart": 0, "bench": "cancelled" if blueprint in G.waiting_blueprints(issues) else None}
    if not G.has_work(blueprint, issues, pulls, elsewhere_closed):
        return {"restart": 0, "bench": None}
    if record["restart"] >= R.RESTARTS:
        return {"restart": 0, "bench": "restarts"}
    if record["restart"] and not any(record["finished"].values()):
        return {"restart": 0, "bench": "nothing"}
    return {"restart": record["restart"] + 1, "bench": None}


def judge(repo, blueprint, seen, run):
    record = R.of_run(R.read(seen["comments"]), run)
    if record and record["how"]:
        return record
    how = "machine lost" if record else "error"
    record = record or R.open_new(repo, blueprint, run, seen)
    return R.measure(repo, blueprint, R.ended(record, how), seen)


def main():
    repo, owner = os.environ["REPO"], os.environ["OWNER"]
    since, token = os.environ.get("SINCE", ""), os.environ.get("MASON_START_TOKEN", "")
    signal = os.environ.get("SIGNAL", "").lower() or None
    if R.cancelled_before_the_lead():
        log("end: sent nothing: the run was cancelled before its lead began")
        return 0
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

    def elsewhere_closed(ref):
        return ref == signal or remote.get(ref) == "closed"

    def send(target, closed):
        dispatch(target, closed, lambda *args: gh(*args, token=token))

    def comment(number, body):
        gh("-X", "POST", "repos/%s/issues/%d/comments" % (repo, number), "-f", "body=" + body)

    def say(line):
        log(line.replace(token, "***") if token else line)

    blueprint = R.number_of(os.environ.get("BLUEPRINT"))
    if blueprint is not None:
        record = judge(repo, blueprint, R.look(repo, blueprint), os.environ["GITHUB_RUN_ID"])
        decision = decide(blueprint, record, issues, pulls, elsewhere_closed)
        R.rewrite(repo, {**record, "next": decision["restart"]})
        if decision["bench"]:
            gh("-X", "POST", "repos/%s/issues/%d/labels" % (repo, blueprint), "-f", "labels[]=" + G.BENCH)
            comment(blueprint, "@%s: %s" % (owner, benched_because(decision["bench"])))
        if decision["restart"]:
            start(repo, signal, send, time.sleep, say)
        return finish(repo, owner, closed, None, bool(token), send, comment, say=say)
    work = G.ready_work(issues, pulls, elsewhere_closed, G.read_blueprints(issues))
    ready = work["number"] if work else None
    return finish(repo, owner, closed, ready, bool(token), send, comment, say=say)


if __name__ == "__main__":
    sys.exit(main())
