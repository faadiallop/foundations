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
from mason_gate import gh  # noqa: E402

WAITED = re.compile(r"^Waited on by:\s*([\w.-]+/[\w.-]+)#(\d+)\s*$", re.M)
ATTEMPTS = 3
PAUSE_SECONDS = 5


def waiters(comments):
    return ["%s#%s" % m for text in comments for m in WAITED.findall(text or "")]


def log(line):
    print(line, file=sys.stderr)


def attempt(what, step):
    """Take a step that the message and the starts can do without. False where GitHub refuses it for good."""
    try:
        step()
        return True
    except subprocess.CalledProcessError as e:
        log("end: GitHub refused %s: %s" % (what, " ".join((e.stderr or "").split())))
        return False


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
    if record["restart"] and record["how"] == "error" and not record["limit"]:
        return {**none, "bench": "failed"}
    if record["restart"] >= R.RESTARTS:
        return {**none, "bench": "restarts"}
    if record["restart"] and not any(record["finished"].values()):
        return {**none, "bench": "nothing"}
    if not has_token:
        return {**none, "bench": "token"}
    return {**none, "restart": record["restart"] + 1}


def judged(repo, blueprint, run, seen, build):
    """The blueprint's records, with this run's filled in where the build's machine did not do it, and begun where a
    step failed before it was."""
    records = R.read(seen["comments"])
    record = R.of_run(records, run)
    if record and record["how"]:
        return records
    how = "error" if not record else "cancelled" if build == "cancelled" else "machine lost"
    whole = record or R.open_new(repo, blueprint, run, seen)
    whole = R.measure(repo, blueprint, R.ended(whole, how, longest=int(os.environ["LEAD_MINUTES"])), seen)
    return [whole if r is record else r for r in records] if record else records + [whole]


def taken_up(records, run, gate_failed):
    """Whether another run has the blueprint of a run that began no record of its own."""
    if not records or R.of_run(records, run):
        return False
    return int(records[-1]["run"]) > int(run) or gate_failed and records[-1]["how"] is None


def put_back(repo, tickets):
    S.put_back(repo, S.building(tickets))
    for t in tickets:
        t["labels"] = [l for l in t["labels"] if l["name"] != S.BUILDING]


def follow(repo, owner, blueprint, run, seen, build, elsewhere_closed, has_token, send_start, bench):
    """Carry the build of one blueprint on, or end it. True when this repository needs no other start from this run."""
    if taken_up(R.read(seen["comments"]), run, build == "skipped"):
        return True
    records = judged(repo, blueprint, run, seen, build)
    issues, pulls = seen["issues"], seen["pulls"]
    if records[-1]["run"] == run:
        put_back(repo, G.tickets_of(blueprint, issues))
    decision = decide(blueprint, run, records, issues, pulls, elsewhere_closed, has_token)
    record = {**R.of_run(records, run), "next": decision["restart"]}
    attempt("the record's edit", lambda: R.rewrite(repo, record))
    if decision["restart"] and not send_start():
        record["next"] = 0
        decision = {**decision, "restart": 0, "bench": "refused"}
    if decision["restart"] or decision["taken"]:
        return True
    if not record["told"]:
        said, can = M.ending(blueprint, decision["bench"], records, issues, pulls, elsewhere_closed)
        benched = bool(decision["bench"]) and bench(blueprint)
        if decision["bench"] and not benched:
            can += ". GitHub refused to put `%s` on #%d, so start the `Mason` workflow by hand instead of taking it off" % (
                G.BENCH, blueprint)
        pull = M.pull_to_tell(blueprint, pulls, records)
        cap = record["cap"] or C.number(next(i for i in issues if i["number"] == blueprint))
        text = M.write(owner, blueprint, said, can, issues, pull, records, R.restarts_used(records), cap, elsewhere_closed,
                       M.answers_itself(blueprint, decision["bench"], issues, pull))
        record["told"], place = M.tell(repo, blueprint, pull, text)
        if benched and place != blueprint:
            record["bench"] = M.on_the_bench(owner, said, can)
        attempt("the record's edit", lambda: R.rewrite(repo, record))
    return False


def ticket_that_stalled(ref, closed, work, cancelled):
    """The ticket here to put on the bench, when a lead of another repository's blueprint, which has no record, was
    cancelled or closed no ticket of it."""
    if not work or str(work["blueprint"]).lower() != ref.lower():
        return None
    moved = any((G.other_blueprint_of(i) or "").lower() == ref.lower() for i in closed)
    return work["number"] if cancelled or not moved else None


def meant(work, owner):
    """The blueprint of this repository that a run whose gate failed would have started, or None."""
    with open(os.environ["GITHUB_EVENT_PATH"]) as f:
        event = json.load(f)
    if not work or not G.owner_started(os.environ["GITHUB_EVENT_NAME"], event, owner):
        return None
    return R.number_of("#%s" % work["blueprint"])


def main():
    """What follows a build, from GitHub and the records alone: BLUEPRINT and LEAD, which the build job passes on where it
    can, serve only a run that began no record."""
    repo, owner, run = os.environ["REPO"], os.environ["OWNER"], os.environ["GITHUB_RUN_ID"]
    token, build = os.environ.get("MASON_START_TOKEN", ""), os.environ.get("BUILD", "")
    signal, ref = os.environ.get("SIGNAL", "").lower() or None, os.environ.get("BLUEPRINT", "")
    recorded = R.since(repo, os.environ.get("SINCE", ""))
    mine = next(((n, R.of_run(found, run)) for n, found in recorded.items() if R.of_run(found, run)), None)
    if mine and (mine[1]["next"] or mine[1]["told"]):
        log("end: sent nothing: this run's record says already what followed")
        return 0
    blueprint = mine[0] if mine else R.number_of(ref)
    abroad = not mine and "/" in ref
    if not mine and build == "cancelled" and not (abroad and os.environ.get("LEAD", "") not in ("", "skipped")):
        log("end: sent nothing: the run was cancelled before its lead began")
        return 0
    issues = G.pages("repos/%s/issues?state=all&per_page=100" % repo)
    pulls = G.pages("repos/%s/pulls?state=all&per_page=100" % repo)
    elsewhere_closed = G.closed_elsewhere(signal, G.read_other_repos(issues))
    blueprints = G.read_blueprints(issues)

    def next_work():
        return G.ready_work(issues, pulls, elsewhere_closed, blueprints)

    if os.environ.get("GATE") == "failure":
        blueprint = meant(next_work(), owner)
        if blueprint is None:
            log("end: sent nothing: the gate failed on a run that would have started no blueprint of this repository")
            return 0
    began = mine[1]["began"] if mine else os.environ.get("SINCE") if abroad else None
    shut = [i for i in issues if "pull_request" not in i and i["state"] == "closed" and began
            and (i.get("closed_at") or "") >= began]
    closed = []
    for i in shut:
        found = waiters([c["body"] for c in G.pages("repos/%s/issues/%d/comments?per_page=100" % (repo, i["number"]))])
        match = G.OF_BLUEPRINT.search(i.get("body") or "")
        closed.append({"number": i["number"], "blueprint": int(match.group(1)) if match else i["number"],
                       "waiters": found})

    def send(target, closed):
        dispatch(target, closed, lambda *args: gh(*args, token=token))

    def comment(number, body):
        attempt("a comment on #%d" % number, lambda: gh(
            "-X", "POST", "repos/%s/issues/%d/comments" % (repo, number), "-f", "body=" + body))

    def bench(number):
        next(i for i in issues if i["number"] == number)["labels"].append({"name": G.BENCH})
        return attempt("the label `%s` on #%d" % (G.BENCH, number), lambda: gh(
            "-X", "POST", "repos/%s/issues/%d/labels" % (repo, number), "-f", "labels[]=" + G.BENCH))

    def say(line):
        log(line.replace(token, "***") if token else line)

    settled = any(r["how"] is None and int(r["run"]) > int(run) for found in recorded.values() for r in found)
    if blueprint is not None:
        seen = {"issues": issues, "pulls": pulls,
                "comments": G.pages("repos/%s/issues/%d/comments?per_page=100" % (repo, blueprint))}
        if mine or G.has_work(blueprint, issues, pulls, elsewhere_closed):
            settled |= follow(repo, owner, blueprint, run, seen, build, elsewhere_closed, bool(token),
                              lambda: start(repo, signal, send, time.sleep, say), bench)
    elif abroad:
        if not os.environ.get("LEAD"):
            put_back(repo, [i for i in issues if (G.other_blueprint_of(i) or "").lower() == ref.lower()])
        stalled = ticket_that_stalled(ref, shut, next_work(), build == "cancelled")
        if stalled:
            bench(stalled)
            comment(stalled, "@%s: the last lead of blueprint %s was cancelled or closed no ticket here, so no other follows "
                             "by itself. Take `%s` off this issue to start one." % (owner, ref, G.BENCH))
            blueprints[ref.lower()] = False
    work = None if settled else next_work()
    return finish(repo, owner, closed, work["number"] if work else None, bool(token), send, comment, time.sleep, say,
                  settled, signal)


if __name__ == "__main__":
    sys.exit(main())
