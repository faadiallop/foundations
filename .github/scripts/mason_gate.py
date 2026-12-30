#!/usr/bin/env python3
import datetime
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mason_cap as C  # noqa: E402

BENCH = "mason-bench"
STARTED = {"mason-building", BENCH}
BLOCKER = re.compile(r"(?<![\w./-])#(\d+)")
OTHER_REPO = re.compile(r"(?<![\w./-])([\w.-]+/[\w.-]+#\d+)")
LONGEST_CALL = 60
WAITS = (2, 5, 10)
PASSES = re.compile(r"HTTP (429|5\d\d)\b|secondary rate limit|something went wrong", re.I)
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


def signal_of(event):
    return ((event.get("inputs") or {}).get("closed") or "").lower()


def closed_elsewhere(signal, remote):
    """Whether an issue in another repo counts as closed: it was read closed, or the start signal names it."""
    read = {ref.lower(): state for ref, state in remote.items()}
    return lambda ref: ref == signal or read.get(ref) == "closed"


def decide(event_name, event, owner, issues, pulls, has_token, remote=None, blueprints=None):
    none = {"start": False, "blueprint": None, "issue": None, "bench": None, "why": None, "can": None}
    if not owner_started(event_name, event, owner):
        return none
    work = ready_work(issues, pulls, closed_elsewhere(signal_of(event), remote or {}), blueprints)
    if work is None:
        return none
    bp = work["blueprint"]
    if has_token:
        return {**none, "start": True, "blueprint": bp, "issue": work["number"]}
    return {**none, "blueprint": bp, "bench": work["number"],
            "why": "this repository has no Actions secret `CLAUDE_CODE_OAUTH_TOKEN`",
            "can": "add the secret (made with `claude setup-token`), then take `%s` off #%d, last, to start the build" % (
                BENCH, work["number"])}


def still_open(bp, issues):
    return len([t for t in issues if t["state"] == "open" and (
        "pull_request" not in t and (other_blueprint_of(t) or "").lower() == bp.lower() if isinstance(bp, str)
        else t in tickets_of(bp, issues))])


def set_aside(bp, issue, issues, blueprints):
    """The issues and blueprints as they stand once this one waits on him."""
    benched = [{**i, "labels": [*i["labels"], {"name": BENCH}]} if i["number"] == issue else i for i in issues]
    return benched, blueprints if isinstance(bp, int) else {**blueprints, bp.lower(): False}


def decide_with_caps(event_name, event, owner, issues, pulls, has_token, remote, blueprints, source, used, has_to_wait):
    """The decision, with the issues that wait for the week's limit, and each start refused before it, as the issue to
    bench, its blueprint, why, what he can do, and whether Mason's scheduled run does it without him."""
    refused, waits = [], []
    while True:
        decision = decide(event_name, event, owner, issues, pulls, has_token, remote, blueprints)
        if decision["bench"]:
            refused.append((decision["bench"], decision["blueprint"], decision["why"], decision["can"], False))
        if not decision["start"]:
            return {**decision, "waits": waits}, refused
        bp, issue = decision["blueprint"], decision["issue"]
        found, unbench = source(bp), C.unbench(BENCH, "#%d" % decision["issue"], "start the build")
        why = C.refusal(found, owner)
        cost = None if why else C.cost_refusal(found)
        late = not (why or cost) and has_to_wait(bp, C.number(found))
        if late and C.over_the_week(C.number(found), 0):
            cost = C.size_refusal(C.number(found))
        if why:
            said, remedy, label_starts_it = why
            can = C.asked(remedy, still_open(bp, issues), used(bp), unbench if label_starts_it else "")
            refused.append((issue, bp, said, can, False))
        elif cost:
            said, remedy, without_him = cost
            refused.append((issue, bp, said, remedy + unbench, without_him))
        elif late:
            waits.append(issue)
        else:
            return {**decision, "waits": waits}, refused
        if found is None:
            return {**decision, "start": False, "blueprint": None, "waits": waits}, refused
        issues, blueprints = set_aside(bp, issue, issues, blueprints)


def outputs(decision):
    bp = decision["blueprint"]
    ref = "" if bp is None else ("#%d" % bp if isinstance(bp, int) else bp)
    return "start=%s\nblueprint=%s\n" % (str(decision["start"]).lower(), ref)


def may_pass(said):
    """Whether an error may pass by itself. `gh` begins GitHub's own answer with "gh: ": where that is missing, none came."""
    return bool(PASSES.search(said)) or not said.startswith("gh: ")


def ask(args, env):
    try:
        return subprocess.run(["gh", "api", *args], check=True, capture_output=True, text=True, env=env,
                              timeout=LONGEST_CALL).stdout
    except subprocess.TimeoutExpired:
        raise subprocess.CalledProcessError(1, "gh", stderr="no answer within %d seconds" % LONGEST_CALL) from None


def made_already(args, path, asked):
    """The comment that these arguments ask for, where GitHub made it since `asked`, though the answer was lost."""
    if "POST" not in args or not path.endswith("/comments"):
        return None
    words = next(a for a in args if a.startswith("body="))[len("body="):].split()
    since = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(asked - 60))
    found = [c for c in pages("%s?since=%s&per_page=100" % (path, since)) if (c["body"] or "").split() == words]
    return json.dumps(found[-1]) if found else None


def gh(*args, token=None):
    """Ask GitHub, and ask again where the error may pass. Labels and edits can be sent twice with no harm, and a comment
    is looked for before it is made again. A start is sent once, since `start` in mason_end.py tries again itself."""
    env, asked = dict(os.environ, GH_TOKEN=token) if token else None, time.time()
    path = next((a for a in args if a.startswith("repos/")), "")
    for tried, wait in enumerate((*WAITS, None)):
        try:
            return ask(args, env)
        except subprocess.CalledProcessError as e:
            if tried and "DELETE" in args and "HTTP 404" in e.stderr:
                return ""
            if path.endswith("/dispatches") or wait is None or not may_pass(e.stderr):
                raise
        time.sleep(wait)
        made = made_already(args, path, asked)
        if made:
            return made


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


def records_of(bp, repo):
    import mason_record as R  # mason_record imports this module
    return [] if isinstance(bp, str) else R.read(pages("repos/%s/issues/%d/comments?per_page=100" % (repo, bp)))


def used_already(bp, repo):
    import mason_record as R  # mason_record imports this module
    return R.used(records_of(bp, repo))[0]


def waits_for_the_week(bp, cap, repo):
    """Whether this build, not yet begun, could take the builds of the last seven days past the week's limit. One that has
    begun goes on to its own cap, and one of another repository leaves no records here to count."""
    import mason_record as R  # mason_record imports this module
    if isinstance(bp, str) or records_of(bp, repo):
        return False
    since = (R.now() - datetime.timedelta(days=C.DAYS_IN_A_WEEK)).strftime(R.STAMP)
    begun = [r for found in R.since(repo, since).values() for r in found if r["began"] >= since]
    return C.over_the_week(cap, R.used(begun)[0])


def refuse(repo, owner, refused, issues, pulls, elsewhere_closed):
    """Put each blueprint refused a start on the bench, and tell him so in the message that ends a build."""
    import mason_message as M  # mason_message imports this module
    import mason_record as R
    for issue, bp, why, can, without_him in refused:
        records, abroad = records_of(bp, repo), isinstance(bp, str)
        pull = None if abroad else M.pull_to_tell(bp, pulls)
        said = "waits for your answer: no lead was started, since %s" % why
        restarts = R.restarts_used(records) if records and records[-1]["next"] else 0
        cap = None if abroad else C.number(next(i for i in issues if i["number"] == bp))
        text = M.write(owner, bp, said, can, issues, pull, records, restarts, cap, elsewhere_closed, without_him)
        gh("-X", "POST", "repos/%s/issues/%d/labels" % (repo, issue), "-f", "labels[]=" + BENCH)
        where, place = M.tell(repo, issue, pull, text)
        if place != issue:
            M.post(repo, [issue], M.on_the_bench(owner, said, can) + " Told in full: %s" % where)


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
    said += "".join("; benched #%d, since %s" % (issue, why) for issue, _, why, _, _ in refused
                    if issue != decision["bench"])
    said += "".join("; #%d waits, since the builds of the last seven days leave too little of the week's $%d" % (issue, C.A_WEEK)
                    for issue in decision.get("waits", ()))
    return "gate: event=%s owner=%s decided: %s" % (what, sent, said)


def main():
    repo, owner = os.environ["REPO"], os.environ["OWNER"]
    with open(os.environ["GITHUB_EVENT_PATH"]) as f:
        event = json.load(f)
    event_name = os.environ["GITHUB_EVENT_NAME"]
    if not owner_started(event_name, event, owner):
        decision, refused = {"start": False, "blueprint": None, "bench": None}, []
    else:
        issues = pages("repos/%s/issues?state=all&per_page=100" % repo)
        pulls, remote = pages("repos/%s/pulls?state=all&per_page=100" % repo), read_other_repos(issues)
        decision, refused = decide_with_caps(
            event_name, event, owner, issues, pulls, os.environ.get("HAS_TOKEN") == "true", remote, read_blueprints(issues),
            lambda bp: C.source(gh, *home_of(bp, repo)), lambda bp: used_already(bp, repo),
            lambda bp, cap: waits_for_the_week(bp, cap, repo))
        refuse(repo, owner, refused, issues, pulls, closed_elsewhere(signal_of(event), remote))
    lines = outputs(decision)
    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as out:
        out.write(lines)
    print(lines, end="")
    print(describe(event_name, event, owner, decision, refused), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
