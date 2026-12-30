#!/usr/bin/env python3
"""Say what Mason's next run has to do, from what GitHub holds now.

Usage: python3 -I next_work.py --owner LOGIN --order REPO,REPO,...
The repos stand in the order of the goals they serve, as his goals page has it today. It reads and changes nothing. The run
follows the list it prints last, from the top.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_tickets import may_be_paid, new_cost  # noqa: E402

PAGE = 100
IN_LINE = 2
HIS_LIST = 5
VERDICT = re.compile(r"^Mason: (taken|later)\.[^\S\n]*(.*?)[^\S\n]*$", re.M | re.I)
FIRST = re.compile(r"first\s*(?:[.,;]|$)", re.I)
SERVES = re.compile(r"\bfor ([\w.-]*\w)", re.I)
SIZES = ("small", "medium", "large")
OF_IDEA = re.compile(r"^Idea:\s*([\w.-]+/[\w.-]+)?#(\d+)\s*$", re.M)
OF_BLUEPRINT = re.compile(r"^Blueprint:\s*([\w.-]+/[\w.-]+)?#(\d+)\s*$", re.M)


def search(query, page):
    out = subprocess.run(["gh", "api", "-X", "GET", "search/issues", "-f", "q=" + query, "-f", "advanced_search=true",
                          "-f", "per_page=%d" % PAGE, "-f", "page=%d" % page],
                         capture_output=True, text=True, check=True, timeout=120).stdout
    return json.loads(out)


def read(ask, query):
    found, page = [], 1
    while True:
        got = ask(query, page)
        if got.get("incomplete_results"):
            raise ValueError("GitHub's answer was incomplete")
        found += got["items"]
        if len(found) >= got["total_count"] or not got["items"]:
            return found
        page += 1


def repo_of(issue):
    return issue["repository_url"].split("/repos/")[1]


def ref(issue):
    return "%s#%d" % (repo_of(issue), issue["number"])


def named(pattern, issue):
    """The issue that a line such as "Idea: #N" names, or None."""
    found = pattern.search(issue["body"] or "")
    return "%s#%s" % (found.group(1) or repo_of(issue), found.group(2)) if found else None


def labels(issue):
    return {label["name"] for label in issue["labels"]}


def verdict(idea):
    """The last verdict that the idea carries, since a later one overrules an earlier."""
    found = VERDICT.findall(idea["body"] or "")
    return (found[-1][0].lower(), found[-1][1]) if found else (None, "")


def place(issue, order, said=""):
    """Where the goal that this serves stands in his order: the one its verdict names, or else the one of its repo."""
    names = [n.lower() for n in SERVES.findall(said)] + [repo_of(issue).split("/")[1].lower()]
    return next((order.index(n) for n in names if n in order), len(order))


def rank(idea, order):
    said = verdict(idea)[1]
    has = {w.lower() for w in re.findall(r"\w+", said)}
    size = next((n for n, word in enumerate(SIZES) if word in has), SIZES.index("medium"))
    return (not FIRST.match(said), place(idea, order, said), "fault" not in has, "frees" not in has, size, idea["created_at"])


def bench_line(issue):
    if new_cost(issue["body"] or "") and not may_be_paid(new_cost(issue["body"])):
        return "Bench: %s %s (a new cost, so it waits for him)" % (ref(issue), issue["title"])
    return "Bench: %s %s" % (ref(issue), issue["title"])


def report(ask, owner, order):
    ideas = read(ask, "user:%s is:issue is:open label:mason-idea author:%s" % (owner, owner))
    blueprints = read(ask, "user:%s is:issue label:mason-blueprint author:%s" % (owner, owner))
    tickets = read(ask, "user:%s is:issue label:mason-ticket" % owner)
    pulls = read(ask, "user:%s is:pr is:open draft:false" % owner)

    in_hand = [b for b in blueprints if b["state"] == "open"]
    handed = [b for b in in_hand if "mason-ready" in labels(b)]
    built = {named(OF_IDEA, b): b for b in blueprints if b["state"] == "closed" and b.get("state_reason") == "completed"}
    planned = {named(OF_IDEA, b) for b in in_hand}
    cut, work = {named(OF_BLUEPRINT, t) for t in tickets}, {}
    for t in tickets:
        if t["state"] == "open":
            work.setdefault(named(OF_BLUEPRINT, t), []).append(t)
    line, starts = {}, []
    for b in handed:
        if "mason-bench" not in labels(b) and any("mason-bench" not in labels(t) for t in work.get(ref(b), [])):
            line.setdefault(repo_of(b), []).append(b)
    for repo, waiting in line.items():
        if not any("mason-building" in labels(t) for b in waiting for t in work[ref(b)]):
            starts.append("Start: the Mason workflow in %s, where %s waits and nothing is building" % (repo, ref(waiting[0])))
    waits_for_merge = {}
    for p in pulls:
        waits_for_merge[repo_of(p)] = waits_for_merge.get(repo_of(p), 0) + 1

    close = [i for i in ideas if ref(i) in built and ref(i) not in planned]
    free = [i for i in ideas if ref(i) not in planned and ref(i) not in built]
    unsorted = [i for i in free if verdict(i)[0] is None]
    later = [i for i in free if verdict(i)[0] == "later"]
    taken = sorted((i for i in free if verdict(i)[0] == "taken"), key=lambda i: rank(i, order))
    unplaced = sorted({repo_of(i) for i in taken if place(i, order, verdict(i)[1]) == len(order)})

    def has_room(issue):
        return len(line.get(repo_of(issue), [])) < IN_LINE and waits_for_merge.get(repo_of(issue), 0) < HIS_LIST
    uncut = sorted((b for b in in_hand if "mason-ready" not in labels(b) and ref(b) not in cut), key=lambda b: place(b, order))
    plans = ["Finish: %s %s (a blueprint with no tickets yet)" % (ref(b), b["title"]) for b in uncut if has_room(b)]
    plans += ["Plan: %s %s" % (ref(i), i["title"]) for i in taken if has_room(i)]
    benched = [i for b in handed for i in [b, *work.get(ref(b), [])] if "mason-bench" in labels(i)]

    out = ["Taken, in their order:"] + ["- %s %s (%s)" % (ref(i), i["title"], verdict(i)[1]) for i in taken]
    out += ["(%s is not in the order given, so what is taken there comes last)" % repo for repo in unplaced]
    out += ["", "Put off:"] + ["- %s %s (%s)" % (ref(i), i["title"], verdict(i)[1]) for i in later]
    out += ["", "In the builder's line:"] + ["- %s %s" % (ref(b), b["title"]) for bs in line.values() for b in bs]
    out += ["", "Pull requests that wait for his merge:"] + ["- %s: %d" % r for r in sorted(waits_for_merge.items())]
    todo = [bench_line(i) for i in benched]
    todo += ["Close: %s %s, built by %s" % (ref(i), i["title"], ref(built[ref(i)])) for i in close]
    todo += ["Sort: %s %s" % (ref(i), i["title"]) for i in unsorted]
    todo += starts
    return "\n".join(out + ["", "Next:"] + (todo + plans[:1] or ["Nothing."]))


def main(argv, ask=search):
    parser = argparse.ArgumentParser(prog="next_work.py")
    parser.add_argument("--owner", required=True)
    parser.add_argument("--order", required=True, type=lambda given: [n.strip().lower() for n in given.split(",") if n.strip()])
    try:
        opts = parser.parse_args(argv)
    except SystemExit as stop:
        return stop.code or 2
    try:
        print(report(ask, opts.owner, opts.order))
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as err:
        said = " ".join((getattr(err, "stderr", None) or str(err)).split())
        print("GitHub could not be read whole (%s), so nothing is said of what comes next." % said, file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
