#!/usr/bin/env python3
"""The gate of Wright's queue workflow. A plain script: no agent, no model call.

  python3 -I wright_gate.py

Reads the event from GITHUB_EVENT_PATH and its name from GITHUB_EVENT_NAME, the
owner from OWNER, the repository from REPO, and HAS_TOKEN ("true" when the secret
CLAUDE_CODE_OAUTH_TOKEN is set). Writes start=true|false and blueprint=<reference> to
GITHUB_OUTPUT: #N for a blueprint of this repo, owner/repo#N for one in another repo. Reads the repository's issues and pull requests through `gh api`.

A build starts only at the owner's own hand and only when there is work:
  - a ticket is ready when it is open, has no Wright label but wright-ticket,
    and every issue under its "## Blocked by" is closed (one in another repo, written
    owner/repo#N, counts as closed when it reads closed or when the start signal names
    it: a workflow dispatch whose input "closed" holds it);
  - a blueprint waits when it is open, not on the bench, has tickets, every one
    closed, and no pull request from its branch wright/b<N>.
  - a ticket here whose first line is "Blueprint: owner/repo#N" belongs to a blueprint in
    another repo. It counts as work when it is ready as above and that blueprint, read
    through the API, is open and not on the bench; a blueprint that cannot be read counts as
    not ready, and the log says so. The repo's own blueprints come first, by number; those
    in other repos follow, by name.
When work is ready and the token is missing, the blueprint goes on the bench
with a comment naming the owner, and no agent starts. For a blueprint in another repo the
bench label and the comment go on the ticket here, since the run may not write there.
The build job runs this script a second time once it holds its turn, so that it builds
what is ready then, not what was ready when the event came.
"""

import json
import os
import re
import subprocess
import sys

BENCH = "wright-bench"
STARTED = {"wright-building", BENCH}
BLOCKER = re.compile(r"(?<![\w./-])#(\d+)")
OTHER_REPO = re.compile(r"(?<![\w./-])([\w.-]+/[\w.-]+#\d+)")
OF_BLUEPRINT = re.compile(r"^Blueprint:\s*#(\d+)\s*$", re.M)
OF_OTHER_BLUEPRINT = re.compile(r"^Blueprint:\s*([\w.-]+/[\w.-]+#\d+)\s*$", re.M)


def names(item):
    return {label["name"] for label in item.get("labels", [])}


def owner_started(event_name, event, owner):
    """True when the event is one of the three that start a build, sent by the owner."""
    if (event.get("sender") or {}).get("login") != owner:
        return False
    if event_name == "workflow_dispatch":
        return True
    if event_name != "issues":
        return False
    label = (event.get("label") or {}).get("name")
    action = event.get("action")
    if action == "labeled" and label == "wright-ready":
        return "wright-blueprint" in names(event.get("issue") or {})
    return action == "unlabeled" and label == BENCH


def blocked_by(body):
    """The issue numbers listed under "## Blocked by"."""
    found, inside = [], False
    for line in (body or "").split("\n"):
        if line.startswith("## "):
            inside = line[3:].strip().lower() == "blocked by"
        elif inside:
            found += [int(n) for n in BLOCKER.findall(line)]
    return found


def other_repo_blockers(body):
    """The issues in other repos listed under "## Blocked by", as owner/repo#N in lower case."""
    found, inside = [], False
    for line in (body or "").split("\n"):
        if line.startswith("## "):
            inside = line[3:].strip().lower() == "blocked by"
        elif inside:
            found += [ref.lower() for ref in OTHER_REPO.findall(line)]
    return found


def ticket_is_ready(t, state, elsewhere_closed):
    return (t["state"] == "open" and not names(t) & STARTED
            and all(state.get(b) == "closed" for b in blocked_by(t.get("body")))
            and all(elsewhere_closed(r) for r in other_repo_blockers(t.get("body"))))


def ready_work(issues, pulls, elsewhere_closed=lambda ref: False, blueprints=None):
    """The work to build, or None: {blueprint, number}. blueprint is N for one of this repo and
    owner/repo#N for one in another repo; number is the issue here to write on, the blueprint
    or, for another repo's, its first ready ticket. blueprints is {owner/repo#N in lower case:
    True when that blueprint is open and not on the bench}."""
    bp = lowest_blueprint_with_work(issues, pulls, elsewhere_closed)
    if bp is not None:
        return {"blueprint": bp, "number": bp}
    state = {i["number"]: i["state"] for i in issues if "pull_request" not in i}
    abroad = {}
    for t in issues:
        match = other_blueprint_of(t)
        if match and ticket_is_ready(t, state, elsewhere_closed) and (blueprints or {}).get(match.lower()):
            abroad.setdefault(match, []).append(t["number"])
    if not abroad:
        return None
    ref = sorted(abroad, key=str.lower)[0]
    return {"blueprint": ref, "number": min(abroad[ref])}


def other_blueprint_of(t):
    """owner/repo#N from a ticket's first "Blueprint:" line, or None."""
    if "pull_request" in t or "wright-ticket" not in names(t):
        return None
    match = OF_OTHER_BLUEPRINT.search(t.get("body") or "")
    return match.group(1) if match else None


def lowest_blueprint_with_work(issues, pulls, elsewhere_closed=lambda ref: False):
    """The lowest-numbered blueprint of this repo with work ready, or None."""
    issues = [i for i in issues if "pull_request" not in i]
    state = {i["number"]: i["state"] for i in issues}
    branches = {(p.get("head") or {}).get("ref") for p in pulls}
    tickets = {}
    for i in issues:
        if "wright-ticket" in names(i):
            match = OF_BLUEPRINT.search(i.get("body") or "")
            if match:
                tickets.setdefault(int(match.group(1)), []).append(i)
    for bp in sorted(i["number"] for i in issues
                     if "wright-blueprint" in names(i) and i["state"] == "open" and BENCH not in names(i)):
        mine = tickets.get(bp, [])
        for t in mine:
            if ticket_is_ready(t, state, elsewhere_closed):
                return bp
        if mine and all(t["state"] == "closed" for t in mine) and "wright/b%d" % bp not in branches:
            return bp
    return None


def decide(event_name, event, owner, issues, pulls, has_token, remote=None, blueprints=None):
    """{start, blueprint, bench, comment} for one event, from the repo's issues and pull requests.
    remote is {owner/repo#N: state} for the blockers in other repos that could be read;
    blueprints is {owner/repo#N: ready} for the blueprints in other repos that could be read."""
    none = {"start": False, "blueprint": None, "bench": None, "comment": None}
    if not owner_started(event_name, event, owner):
        return none
    signal = ((event.get("inputs") or {}).get("closed") or "").lower()
    read = {ref.lower(): state for ref, state in (remote or {}).items()}
    work = ready_work(issues, pulls, lambda ref: ref == signal or read.get(ref) == "closed", blueprints)
    if work is None:
        return none
    bp = work["blueprint"]
    if has_token:
        return {**none, "start": True, "blueprint": bp}
    what = "this blueprint" if isinstance(bp, int) else "blueprint %s (this issue is its ticket here)" % bp
    comment = ("@%s: work is ready on %s, but this repository has no Actions secret "
               "`CLAUDE_CODE_OAUTH_TOKEN`, so no build started. Add the secret (made with "
               "`claude setup-token`), then take `%s` off this issue to start it." % (owner, what, BENCH))
    return {**none, "blueprint": bp, "bench": work["number"], "comment": comment}


def outputs(decision):
    """The lines for GITHUB_OUTPUT: #N for a blueprint of this repo, owner/repo#N for another's."""
    bp = decision["blueprint"]
    ref = "" if bp is None else ("#%d" % bp if isinstance(bp, int) else bp)
    return "start=%s\nblueprint=%s\n" % (str(decision["start"]).lower(), ref)


def gh(*args):
    return subprocess.run(["gh", "api", *args], check=True, capture_output=True, text=True).stdout


def pages(path):
    out = gh("--paginate", "--slurp", path)
    return [item for page in json.loads(out) for item in page]


def read_other_repos(issues):
    """{owner/repo#N: state} for each blocker in another repo that gh can read."""
    out = {}
    for i in issues:
        for ref in other_repo_blockers(i.get("body")):
            repo, number = ref.split("#")
            try:
                out[ref] = json.loads(gh("repos/%s/issues/%s" % (repo, number)))["state"]
            except (subprocess.CalledProcessError, ValueError, KeyError):
                pass
    return out


def read_blueprints(issues, fetch=None, say=print):
    """{owner/repo#N in lower case: True when open and not on the bench} for each blueprint in
    another repo that the tickets name. One that cannot be read is left out, and say is told."""
    fetch = fetch or (lambda path: json.loads(gh(path)))
    out = {}
    for t in issues:
        ref = other_blueprint_of(t)
        if not ref or ref.lower() in out:
            continue
        repo, number = ref.lower().split("#")
        try:
            got = fetch("repos/%s/issues/%s" % (repo, number))
            out[ref.lower()] = got["state"] == "open" and BENCH not in names(got)
        except (subprocess.CalledProcessError, ValueError, KeyError, TypeError):
            say("The blueprint %s cannot be read, so its tickets count as not ready." % ref)
    return out


def describe(event_name, event, owner, decision):
    """One line for the log: the event, whether the owner sent it, and the decision."""
    action = event.get("action")
    what = "%s/%s" % (event_name, action) if action else event_name
    label = (event.get("label") or {}).get("name")
    if label:
        what += " " + label
    sent = "yes" if (event.get("sender") or {}).get("login") == owner else "no"
    if decision["start"]:
        said = "starts blueprint %s" % ("#%d" % decision["blueprint"] if isinstance(decision["blueprint"], int)
                                        else decision["blueprint"])
    elif decision["bench"]:
        said = "benches #%d (no token)" % decision["bench"]
    elif sent == "no" or not owner_started(event_name, event, owner):
        said = "starts nothing (not an event that starts a build)"
    else:
        said = "nothing is ready"
    return "gate: event=%s owner=%s decided: %s" % (what, sent, said)


def main():
    repo, owner = os.environ["REPO"], os.environ["OWNER"]
    with open(os.environ["GITHUB_EVENT_PATH"]) as f:
        event = json.load(f)
    event_name = os.environ["GITHUB_EVENT_NAME"]
    if not owner_started(event_name, event, owner):
        decision = {"start": False, "blueprint": None, "bench": None, "comment": None}
    else:
        issues = pages("repos/%s/issues?state=all&per_page=100" % repo)
        decision = decide(event_name, event, owner, issues,
                          pages("repos/%s/pulls?state=all&per_page=100" % repo),
                          os.environ.get("HAS_TOKEN") == "true", read_other_repos(issues),
                          read_blueprints(issues))
    if decision["bench"]:
        n = decision["bench"]
        gh("-X", "POST", "repos/%s/issues/%d/labels" % (repo, n), "-f", "labels[]=" + BENCH)
        gh("-X", "POST", "repos/%s/issues/%d/comments" % (repo, n), "-f", "body=" + decision["comment"])
    lines = outputs(decision)
    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as out:
        out.write(lines)
    print(lines, end="")
    print(describe(event_name, event, owner, decision), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
