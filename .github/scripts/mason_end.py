#!/usr/bin/env python3
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mason_cap as C  # noqa: E402
import mason_gate as G  # noqa: E402
import mason_message as M  # noqa: E402
import mason_record as R  # noqa: E402
import mason_stop as S  # noqa: E402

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


def finish(repo, owner, closed, ready, has_token, send, comment, sleep=time.sleep, say=log, settled=False,
           signal=None):
    attempted = settled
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
        elif not start(repo, signal, send, sleep, say):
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


def cap_is_reached(record, records):
    return record["how"] == "building cap" or bool(record["cap"]) and C.reached(record["cap"], R.used(records)[0])


def decide(blueprint, run, records, issues, pulls, elsewhere_closed, has_token):
    """What follows the lead of `run`: the number of the restart to send (0 for none), and why the blueprint goes on
    the bench (None where it does not). `taken` says that a later run has the blueprint, and all that follows is its."""
    record = R.of_run(records, run)
    none = {"restart": 0, "bench": None, "taken": False}
    if records[-1]["run"] != run:
        return {**none, "taken": True}
    if record["how"] == "cancelled":
        pull = M.pull_to_tell(blueprint, pulls, records)
        waits = blueprint in G.waiting_blueprints(issues) and not (pull and pull["state"] != "open")
        return {**none, "bench": "cancelled" if waits else None}
    if not G.has_work(blueprint, issues, pulls, elsewhere_closed):
        return none
    if cap_is_reached(record, records):
        return {**none, "bench": "cap"}
    if record["restart"] >= R.RESTARTS:
        return {**none, "bench": "restarts"}
    if record["restart"] and not any(record["finished"].values()):
        return {**none, "bench": "nothing"}
    if not has_token:
        return {**none, "bench": "token"}
    return {**none, "restart": record["restart"] + 1}


def judged(repo, blueprint, run, seen):
    """The blueprint's records, with this run's filled in where the build's machine did not do it, and begun where a
    step failed before it was."""
    records = R.read(seen["comments"])
    record = R.of_run(records, run)
    if record and record["how"]:
        return records
    how = "machine lost" if record else "error"
    whole = record or R.open_new(repo, blueprint, run, seen)
    whole = R.measure(repo, blueprint, R.ended(whole, how), seen)
    return [whole if r is record else r for r in records] if record else records + [whole]


def follow(repo, owner, blueprint, run, seen, elsewhere_closed, has_token, send_start, bench):
    """Carry the build of one blueprint on, or end it. True when this repository needs no other start from this run."""
    records = judged(repo, blueprint, run, seen)
    issues, pulls = seen["issues"], seen["pulls"]
    if records[-1]["run"] == run:
        left = S.building(G.tickets_of(blueprint, issues))
        S.put_back(repo, left)
        for t in issues:
            if t["number"] in left:
                t["labels"] = [l for l in t["labels"] if l["name"] != S.BUILDING]
    decision = decide(blueprint, run, records, issues, pulls, elsewhere_closed, has_token)
    record = {**R.of_run(records, run), "next": decision["restart"]}
    R.rewrite(repo, record)
    if decision["restart"] and not send_start():
        record["next"] = 0
        decision = {**decision, "restart": 0, "bench": "refused"}
    if decision["restart"] or decision["taken"]:
        return True
    if not record["told"]:
        said, can = M.ending(blueprint, decision["bench"], records, issues, pulls, elsewhere_closed)
        pull = M.pull_to_tell(blueprint, pulls, records)
        cap = record["cap"] or C.number(next(i for i in issues if i["number"] == blueprint))
        text = M.write(owner, blueprint, said, can, issues, pull, records, R.restarts_used(records), cap, elsewhere_closed)
        if decision["bench"]:
            bench(blueprint)
        record["told"], place = M.tell(repo, blueprint, pull, text)
        if decision["bench"] and place != blueprint:
            record["bench"] = M.on_the_bench(owner, said, can)
        R.rewrite(repo, record)
    return False


def ticket_that_stalled(ref, closed, work, cancelled):
    """The ticket here to put on the bench, when a lead of another repository's blueprint, which has no record, was
    cancelled or closed no ticket of it."""
    if not work or str(work["blueprint"]).lower() != ref.lower():
        return None
    moved = any((G.other_blueprint_of(i) or "").lower() == ref.lower() for i in closed)
    return work["number"] if cancelled or not moved else None


def main():
    repo, owner = os.environ["REPO"], os.environ["OWNER"]
    since, token = os.environ.get("SINCE", ""), os.environ.get("MASON_START_TOKEN", "")
    signal, ref = os.environ.get("SIGNAL", "").lower() or None, os.environ.get("BLUEPRINT", "")
    if R.cancelled_before_the_lead():
        log("end: sent nothing: the run was cancelled before its lead began")
        return 0
    issues = G.pages("repos/%s/issues?state=all&per_page=100" % repo)
    pulls = G.pages("repos/%s/pulls?state=all&per_page=100" % repo)
    shut = [i for i in issues if "pull_request" not in i and i["state"] == "closed" and since
            and (i.get("closed_at") or "") >= since]
    closed = []
    for i in shut:
        found = waiters([c["body"] for c in G.pages("repos/%s/issues/%d/comments?per_page=100" % (repo, i["number"]))])
        match = G.OF_BLUEPRINT.search(i.get("body") or "")
        closed.append({"number": i["number"], "blueprint": int(match.group(1)) if match else i["number"],
                       "waiters": found})
    elsewhere_closed = G.closed_elsewhere(signal, G.read_other_repos(issues))

    def send(target, closed):
        dispatch(target, closed, lambda *args: gh(*args, token=token))

    def comment(number, body):
        gh("-X", "POST", "repos/%s/issues/%d/comments" % (repo, number), "-f", "body=" + body)

    def bench(number):
        gh("-X", "POST", "repos/%s/issues/%d/labels" % (repo, number), "-f", "labels[]=" + G.BENCH)
        next(i for i in issues if i["number"] == number)["labels"].append({"name": G.BENCH})

    def say(line):
        log(line.replace(token, "***") if token else line)

    def next_work():
        return G.ready_work(issues, pulls, elsewhere_closed, blueprints)

    blueprint, blueprints, settled = R.number_of(ref), G.read_blueprints(issues), False
    if blueprint is not None:
        seen = {"issues": issues, "pulls": pulls,
                "comments": G.pages("repos/%s/issues/%d/comments?per_page=100" % (repo, blueprint))}
        run = os.environ["GITHUB_RUN_ID"]
        if R.of_run(R.read(seen["comments"]), run) or G.has_work(blueprint, issues, pulls, elsewhere_closed):
            settled = follow(repo, owner, blueprint, run, seen, elsewhere_closed, bool(token),
                             lambda: start(repo, signal, send, time.sleep, say), bench)
    elif "/" in ref:
        stalled = ticket_that_stalled(ref, shut, next_work(), os.environ.get("LEAD") == "cancelled")
        if stalled:
            bench(stalled)
            comment(stalled, "@%s: the last lead of blueprint %s was cancelled or closed no ticket here, so no other follows "
                             "by itself. Take `%s` off this issue to start one." % (owner, ref, G.BENCH))
            blueprints[ref.lower()] = False
    work = None if settled else next_work()
    return finish(repo, owner, closed, work["number"] if work else None, bool(token), send, comment, say=say,
                  settled=settled, signal=signal)


if __name__ == "__main__":
    sys.exit(main())
