#!/usr/bin/env python3
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mason_cap as C  # noqa: E402

BENCH = "mason-bench"
STARTED = {"mason-building", BENCH}
BLOCKER = re.compile(r"(?<![\w./-])#(\d+)")
OTHER_REPO = re.compile(r"(?<![\w./-])([\w.-]+/[\w.-]+#\d+)")
OF_BLUEPRINT = re.compile(r"^Blueprint:\s*#(\d+)\s*$", re.M)
OF_OTHER_BLUEPRINT = re.compile(r"^Blueprint:\s*([\w.-]+/[\w.-]+#\d+)\s*$", re.M)


def names(item):
    return {label["name"] for label in item.get("labels", [])}


def owner_started(event_name, event, owner):
    if (event.get("sender") or {}).get("login") != owner:
        return False
    if event_name == "workflow_dispatch":
        return True
    if event_name != "issues":
        return False
    label = (event.get("label") or {}).get("name")
    action = event.get("action")
    if action == "labeled" and label == "mason-ready":
        return "mason-blueprint" in names(event.get("issue") or {})
    return action == "unlabeled" and label == BENCH


def blocked_by(body):
    found, inside = [], False
    for line in (body or "").split("\n"):
        if line.startswith("## "):
            inside = line[3:].strip().lower() == "blocked by"
        elif inside:
            found += [int(n) for n in BLOCKER.findall(line)]
    return found


def other_repo_blockers(body):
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
    if "pull_request" in t or "mason-ticket" not in names(t):
        return None
    match = OF_OTHER_BLUEPRINT.search(t.get("body") or "")
    return match.group(1) if match else None


def tickets_of(blueprint, issues):
    out = []
    for i in issues:
        if "pull_request" not in i and "mason-ticket" in names(i):
            match = OF_BLUEPRINT.search(i.get("body") or "")
            if match and int(match.group(1)) == blueprint:
                out.append(i)
    return out


def waiting_blueprints(issues):
    return sorted(i["number"] for i in issues if "pull_request" not in i
                  and "mason-blueprint" in names(i) and i["state"] == "open" and BENCH not in names(i))


def pulls_of(blueprint, pulls):
    """The pull requests of this blueprint's branch, never one from a fork's branch of the same name."""
    def home(side):
        return (side.get("repo") or {}).get("full_name")
    return [p for p in pulls if p["head"]["ref"] == "mason/b%d" % blueprint and home(p["head"]) == home(p.get("base") or {})]


def has_work(blueprint, issues, pulls, elsewhere_closed=lambda ref: False):
    if blueprint not in waiting_blueprints(issues):
        return False
    state = {i["number"]: i["state"] for i in issues if "pull_request" not in i}
    mine = tickets_of(blueprint, issues)
    if any(ticket_is_ready(t, state, elsewhere_closed) for t in mine):
        return True
    if not mine or any(t["state"] == "open" for t in mine):
        return False
    found = pulls_of(blueprint, pulls)
    return not found or any(p.get("state") == "open" and p.get("draft") for p in found)


def lowest_blueprint_with_work(issues, pulls, elsewhere_closed=lambda ref: False):
    return next((bp for bp in waiting_blueprints(issues) if has_work(bp, issues, pulls, elsewhere_closed)), None)


def decide(event_name, event, owner, issues, pulls, has_token, remote=None, blueprints=None):
    none = {"start": False, "blueprint": None, "issue": None, "bench": None, "comment": None}
    if not owner_started(event_name, event, owner):
        return none
    signal = ((event.get("inputs") or {}).get("closed") or "").lower()
    read = {ref.lower(): state for ref, state in (remote or {}).items()}
    work = ready_work(issues, pulls, lambda ref: ref == signal or read.get(ref) == "closed", blueprints)
    if work is None:
        return none
    bp = work["blueprint"]
    if has_token:
        return {**none, "start": True, "blueprint": bp, "issue": work["number"]}
    what = called(bp)
    comment = ("@%s: work is ready on %s, but this repository has no Actions secret "
               "`CLAUDE_CODE_OAUTH_TOKEN`, so no build started. Add the secret (made with "
               "`claude setup-token`), then take `%s` off this issue to start it." % (owner, what, BENCH))
    return {**none, "blueprint": bp, "bench": work["number"], "comment": comment}


def called(bp):
    return "this blueprint" if isinstance(bp, int) else "blueprint %s (this issue is its ticket here)" % bp


def still_open(bp, issues):
    return len([t for t in issues if t["state"] == "open" and (
        "pull_request" not in t and (other_blueprint_of(t) or "").lower() == bp.lower() if isinstance(bp, str)
        else t in tickets_of(bp, issues))])


def set_aside(bp, issue, issues, blueprints):
    """The issues and blueprints as they stand once this one waits on him."""
    benched = [{**i, "labels": [*i["labels"], {"name": BENCH}]} if i["number"] == issue else i for i in issues]
    return benched, blueprints if isinstance(bp, int) else {**blueprints, bp.lower(): False}


def decide_with_caps(event_name, event, owner, issues, pulls, has_token, remote, blueprints, source, used):
    """The decision, and each blueprint set aside before it, as the issue to bench, why, and the comment that tells him."""
    refused = []
    while True:
        decision = decide(event_name, event, owner, issues, pulls, has_token, remote, blueprints)
        if not decision["start"]:
            return decision, refused
        bp, issue = decision["blueprint"], decision["issue"]
        found = source(bp)
        why = C.refusal(found, owner)
        if why is None:
            return decision, refused
        refused.append((issue, why[0], C.refused(owner, called(bp), *why, still_open(bp, issues), used(bp), BENCH)))
        if found is None:
            return {**decision, "start": False, "blueprint": None}, refused
        issues, blueprints = set_aside(bp, issue, issues, blueprints)


def outputs(decision):
    bp = decision["blueprint"]
    ref = "" if bp is None else ("#%d" % bp if isinstance(bp, int) else bp)
    return "start=%s\nblueprint=%s\n" % (str(decision["start"]).lower(), ref)


def gh(*args):
    return subprocess.run(["gh", "api", *args], check=True, capture_output=True, text=True).stdout


def pages(path):
    out = gh("--paginate", "--slurp", path)
    return [item for page in json.loads(out) for item in page]


def read_other_repos(issues):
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


def home_of(bp, repo):
    """The repo and the number of a blueprint, here or elsewhere."""
    where, number = (repo, bp) if isinstance(bp, int) else bp.split("#")
    return where, int(number)


def used_already(bp, repo):
    from mason_record import read, used  # mason_record imports this module
    if isinstance(bp, str):
        return 0
    return used(read(pages("repos/%s/issues/%d/comments?per_page=100" % (repo, bp))))[0]


def describe(event_name, event, owner, decision, refused=()):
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
    said += "".join("; benched #%d, since %s" % (issue, why) for issue, why, _ in refused)
    return "gate: event=%s owner=%s decided: %s" % (what, sent, said)


def main():
    repo, owner = os.environ["REPO"], os.environ["OWNER"]
    with open(os.environ["GITHUB_EVENT_PATH"]) as f:
        event = json.load(f)
    event_name = os.environ["GITHUB_EVENT_NAME"]
    if not owner_started(event_name, event, owner):
        decision, refused = {"start": False, "blueprint": None, "bench": None, "comment": None}, []
    else:
        issues = pages("repos/%s/issues?state=all&per_page=100" % repo)
        decision, refused = decide_with_caps(
            event_name, event, owner, issues, pages("repos/%s/pulls?state=all&per_page=100" % repo),
            os.environ.get("HAS_TOKEN") == "true", read_other_repos(issues), read_blueprints(issues),
            lambda bp: C.source(gh, *home_of(bp, repo)), lambda bp: used_already(bp, repo))
    to_bench = [(issue, comment) for issue, _, comment in refused]
    if decision["bench"]:
        to_bench.append((decision["bench"], decision["comment"]))
    for n, comment in to_bench:
        gh("-X", "POST", "repos/%s/issues/%d/labels" % (repo, n), "-f", "labels[]=" + BENCH)
        gh("-X", "POST", "repos/%s/issues/%d/comments" % (repo, n), "-f", "body=" + comment)
    lines = outputs(decision)
    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as out:
        out.write(lines)
    print(lines, end="")
    print(describe(event_name, event, owner, decision, refused), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
