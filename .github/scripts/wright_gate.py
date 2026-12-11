#!/usr/bin/env python3
"""The gate of Wright's queue workflow. A plain script: no agent, no model call.

  python3 -I wright_gate.py

Reads the event from GITHUB_EVENT_PATH and its name from GITHUB_EVENT_NAME, the
owner from OWNER, the repository from REPO, and HAS_TOKEN ("true" when the secret
CLAUDE_CODE_OAUTH_TOKEN is set). Writes start=true|false and blueprint=N to
GITHUB_OUTPUT. Reads the repository's issues and pull requests through `gh api`.

A build starts only at the owner's own hand and only when there is work:
  - a ticket is ready when it is open, has no Wright label but wright-ticket,
    and every issue under its "## Blocked by" is closed (one in another repo, written
    owner/repo#N, counts as closed when it reads closed or when the start signal's
    payload names it as "closed");
  - a blueprint waits when it is open, not on the bench, has tickets, every one
    closed, and no pull request from its branch wright/b<N>.
When work is ready and the token is missing, the blueprint goes on the bench
with a comment naming the owner, and no agent starts.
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


def names(item):
    return {label["name"] for label in item.get("labels", [])}


def owner_started(event_name, event, owner):
    """True when the event is one of the four that start a build, sent by the owner."""
    if (event.get("sender") or {}).get("login") != owner:
        return False
    if event_name in ("workflow_dispatch", "repository_dispatch"):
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


def lowest_blueprint_with_work(issues, pulls, elsewhere_closed=lambda ref: False):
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
            if (t["state"] == "open" and not names(t) & STARTED
                    and all(state.get(b) == "closed" for b in blocked_by(t.get("body")))
                    and all(elsewhere_closed(r) for r in other_repo_blockers(t.get("body")))):
                return bp
        if mine and all(t["state"] == "closed" for t in mine) and "wright/b%d" % bp not in branches:
            return bp
    return None


def decide(event_name, event, owner, issues, pulls, has_token, remote=None):
    """{start, blueprint, bench, comment} for one event, from the repo's issues and pull requests.
    remote is {owner/repo#N: state} for the blockers in other repos that could be read."""
    none = {"start": False, "blueprint": None, "bench": None, "comment": None}
    if not owner_started(event_name, event, owner):
        return none
    signal = ((event.get("client_payload") or {}).get("closed") or "").lower()
    read = {ref.lower(): state for ref, state in (remote or {}).items()}
    bp = lowest_blueprint_with_work(issues, pulls, lambda ref: ref == signal or read.get(ref) == "closed")
    if bp is None:
        return none
    if has_token:
        return {**none, "start": True, "blueprint": bp}
    comment = ("@%s: work is ready on this blueprint, but this repository has no Actions secret "
               "`CLAUDE_CODE_OAUTH_TOKEN`, so no build started. Add the secret (made with "
               "`claude setup-token`), then take `%s` off this issue to start it." % (owner, BENCH))
    return {**none, "blueprint": bp, "bench": bp, "comment": comment}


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
                          os.environ.get("HAS_TOKEN") == "true", read_other_repos(issues))
    if decision["bench"]:
        n = decision["bench"]
        gh("-X", "POST", "repos/%s/issues/%d/labels" % (repo, n), "-f", "labels[]=" + BENCH)
        gh("-X", "POST", "repos/%s/issues/%d/comments" % (repo, n), "-f", "body=" + decision["comment"])
    lines = "start=%s\nblueprint=%s\n" % (str(decision["start"]).lower(), decision["blueprint"] or "")
    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as out:
        out.write(lines)
    print(lines, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
