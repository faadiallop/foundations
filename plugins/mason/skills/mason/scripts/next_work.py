#!/usr/bin/env python3
"""Say what Mason's next run has to do, from what GitHub holds now.

Usage: python3 -I -B next_work.py --owner LOGIN --order REPO,REPO,...
The repos stand in the order of the goals they serve, as his goals page has it today. It reads and changes nothing. The run
follows the list it prints last, from the top.
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_tickets import may_be_paid, new_cost, slices  # noqa: E402

PAGE = 100
IN_LINE = 2
HIS_LIST = 5
MERGES_WITHOUT_HIM = {"apologetics-bootcamp"}  # the one repo that the merge rule counts as machinery in full
HELD, CLAIMS = timedelta(hours=3), 2  # how long a session that began to plan or to file has the work to itself
STAMP, SECONDS = "%Y-%m-%dT%H:%MZ", "%Y-%m-%dT%H:%M:%SZ"
READY, BENCH, BUILDING = "mason-ready", "mason-bench", "mason-building"
SIZES = ("small", "medium", "large")
VERDICT = re.compile(r"^Mason: (taken|later)\.[^\S\n]*(.*?)\s*\Z", re.M | re.I)
FIRST = re.compile(r"first\s*(?:[.,:;]|$)", re.I)
SERVES = re.compile(r"\bfor ([\w.-]*\w)", re.I)
CLAIM = re.compile(r"\bPlanning since (\d{4}-\d\d-\d\dT\d\d:\d\dZ)")
HIS_YES = re.compile(r"until he says yes to (.+)", re.I)
IDEA_LINE = re.compile(r"^[^\w\n]*Idea:(.*)$", re.M | re.I)
BLUEPRINT_LINE = re.compile(r"^Blueprint:(.*)$", re.M)
BLOCKED_BY = re.compile(r"^## Blocked by[^\S\n]*\n(.*?)(?=^## |\Z)", re.M | re.S)
REF = re.compile(r"([\w.-]+/[\w.-]+)?#(\d+)")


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


def key(issue):
    """Its ref as it is compared: GitHub takes a repo's name in any letters."""
    return ref(issue).lower()


def named(pattern, issue):
    """Every issue that the lines or the section found by this pattern name."""
    return ["%s#%s" % ((repo or repo_of(issue)).lower(), number)
            for text in pattern.findall(issue["body"] or "") for repo, number in REF.findall(text)]


def blueprint_of(ticket):
    return next(iter(named(BLUEPRINT_LINE, ticket)), None)


def labels(issue):
    return {label["name"] for label in issue["labels"]}


def verdict(idea):
    """What the last line of the idea's text says of it. A line like it higher up is his own words, or has more of them below
    it that nobody has weighed yet."""
    found = VERDICT.search(idea["body"] or "")
    return (found.group(1).lower(), found.group(2)) if found else (None, "")


def words_of(idea):
    """What its verdict says for its rank. What stands after a colon only tells which part is taken."""
    return verdict(idea)[1].split(":")[0]


def place(issue, order, said=""):
    """Where the goal that this serves stands in his order: the one its verdict names, or else the one of its repo."""
    names = [n.lower() for n in SERVES.findall(said)] + [repo_of(issue).split("/")[1].lower()]
    return next((order.index(n) for n in names if n in order), len(order))


def rank(idea, order):
    said = words_of(idea)
    has = {w.lower() for w in re.findall(r"\w+", said)}
    size = next((n for n, word in enumerate(SIZES) if word in has), SIZES.index("medium"))
    return (not FIRST.match(said), place(idea, order, said), "fault" not in has, "core" not in has, "frees" not in has, size,
            idea["created_at"])


def begun_in_vain(idea):
    """Why this idea is to be put off, where its planning was begun more than once and no blueprint came of it, or None."""
    begun = CLAIM.findall(verdict(idea)[1])
    return "its planning was begun %d times and never filed" % len(begun) if len(begun) >= CLAIMS else None


def being_planned(idea, now):
    """Why no other session plans this idea now, or None."""
    begun = CLAIM.findall(verdict(idea)[1])
    return "being planned since %s" % begun[-1] if begun and now - datetime.strptime(begun[-1], STAMP) < HELD else None


def cost_he_has_not_accepted(blueprint):
    cost = new_cost(blueprint["body"] or "")
    return cost if cost and not may_be_paid(cost) else None


def queue(ask, owner, handed, tickets):
    """How many blueprints stand in each repo's line, and a start for each repo where work is ready and nothing is building."""
    line, left = {}, []
    for b in handed:
        its = [t for t in tickets if blueprint_of(t) == key(b) and BENCH not in labels(t)]
        if its and BENCH not in labels(b):
            line[repo_of(b)] = line.get(repo_of(b), 0) + 1
            left += [(b, t) for t in its]
    still_open, busy, ready = {key(t) for t in tickets}, {repo_of(t) for t in tickets if BUILDING in labels(t)}, {}
    elsewhere = {name for _, t in left for name in named(BLOCKED_BY, t) if name.split("#")[0] != repo_of(t).lower()}
    for repo in sorted({name.split("#")[0] for name in elsewhere - still_open}):
        if repo.startswith(owner.lower() + "/"):  # one of his may be open and no ticket; of a stranger's the gate judges
            still_open |= {key(i) for i in read(ask, "repo:%s is:issue is:open" % repo)}
    for b, t in left:
        if not still_open.intersection(named(BLOCKED_BY, t)):
            ready.setdefault(repo_of(t), b)
    return line, ["Start: the Mason workflow in %s, where %s waits and nothing is building" % (repo, ref(b))
                  for repo, b in ready.items() if repo not in busy]


def waiting_for_his_merge(ask, owner):
    """How many pull requests of his own, or of his agents, wait for him in each repo."""
    count = {}
    for p in read(ask, "user:%s is:pr is:open draft:false" % owner):
        ours = p["user"]["login"].lower() == owner.lower() or p["user"].get("type") == "Bot"
        if ours and repo_of(p).split("/")[1].lower() not in MERGES_WITHOUT_HIM:
            count[repo_of(p)] = count.get(repo_of(p), 0) + 1
    return count


def finished_lately(ask, his, now):
    a_day_ago = now - timedelta(days=1)
    found = read(ask, "%s is:closed reason:completed label:mason-blueprint closed:>=%s" % (his, a_day_ago.date()))
    return [b for b in found if b["closed_at"] >= a_day_ago.strftime(SECONDS)]


def finished_since(ask, his, ideas):
    """The blueprints built since the oldest of these ideas was filed. A search lists a thousand at most, so it asks for no
    more than it needs."""
    if not ideas:
        return []
    return read(ask, "%s is:closed reason:completed label:mason-blueprint created:>=%s"
                % (his, min(i["created_at"] for i in ideas)[:10]))


def cut_from(ask, owner, blueprint):
    """Every ticket, open or closed, in its own repo or another, that was cut from this blueprint."""
    return {key(t): t
            for where, name in (("repo:" + repo_of(blueprint), "#%d" % blueprint["number"]), ("user:" + owner, ref(blueprint)))
            for t in read(ask, '%s is:issue label:mason-ticket "Blueprint: %s" in:body' % (where, name))
            if blueprint_of(t) == key(blueprint)}.values()


def never_handed_over(ask, owner, blueprint, now):
    """Whether whoever filed this blueprint stopped before its tickets were all filed and it was marked ready. One that a
    session builds has them all, and is on the bench or has a ticket that somebody took up."""
    if now - datetime.strptime(blueprint["updated_at"], SECONDS) < HELD:
        return False
    cut = cut_from(ask, owner, blueprint)
    taken_up = BENCH in labels(blueprint) or any(t["state"] != "open" or labels(t) & {BENCH, BUILDING} for t in cut)
    return len(cut) < max(1, len(slices(blueprint["body"] or ""))) or not taken_up


def section(title, lines, notes=()):
    return [title + ":", *("- " + line for line in lines), *("(%s)" % note for note in notes), ""]


def report(ask, owner, order, now):
    his = "user:%s is:issue author:%s" % (owner, owner)
    ideas = read(ask, his + " is:open label:mason-idea")
    in_hand = read(ask, his + " is:open label:mason-blueprint")
    tickets = read(ask, "user:%s is:issue is:open label:mason-ticket" % owner)
    line, starts = queue(ask, owner, [b for b in in_hand if READY in labels(b)], tickets)
    his_list = waiting_for_his_merge(ask, owner)

    built = {idea: b for b in finished_since(ask, his, ideas) for idea in named(IDEA_LINE, b)}
    planned = {idea for b in in_hand for idea in named(IDEA_LINE, b)}
    free = [i for i in ideas if key(i) not in planned]
    close = [i for i in free if key(i) in built and i.get("state_reason") != "reopened"]
    free = [i for i in free if i not in close]
    later = [i for i in free if verdict(i)[0] == "later"]
    taken = sorted((i for i in free if verdict(i)[0] == "taken"), key=lambda i: rank(i, order))
    in_vain = [i for i in taken if begun_in_vain(i)]
    unplaced = sorted({repo_of(i) for i in taken if place(i, order, words_of(i)) == len(order)})

    def full(issue):
        """Why nothing more is planned now for this one's repo, or None."""
        if his_list.get(repo_of(issue), 0) >= HIS_LIST:
            return "%d pull requests there wait for his merge" % his_list[repo_of(issue)]
        in_line = line.get(repo_of(issue), 0)
        return "%d builds there wait their turn" % in_line if in_line >= IN_LINE else None

    def passed_over(idea):
        return being_planned(idea, now) or begun_in_vain(idea) or full(idea)
    dear = [b for b in in_hand if cost_he_has_not_accepted(b)]
    handed = [b for b in in_hand if READY in labels(b) and b not in dear]
    half_filed = sorted((b for b in in_hand if READY not in labels(b) and b not in dear and never_handed_over(ask, owner, b, now)),
                        key=lambda b: place(b, order))
    plans = ["Finish: %s %s (a blueprint that no build was given)" % (ref(b), b["title"]) for b in half_filed if not full(b)]
    plans += ["Plan: %s %s" % (ref(i), i["title"]) for i in taken if not passed_over(i)]
    benched = [i for b in handed for i in [b, *(t for t in tickets if blueprint_of(t) == key(b))] if BENCH in labels(i)]

    out = section("Taken, in their order", ["%s %s (%s)%s" % (
        ref(i), i["title"], verdict(i)[1], ", not planned now: " + passed_over(i) if passed_over(i) else "") for i in taken],
        ["%s is not in the order given, so what is taken there comes last" % repo for repo in unplaced])
    out += section("Waits for his yes to a new cost", [
        "%s %s (%s)" % (ref(b), b["title"], cost_he_has_not_accepted(b)) for b in dear] + [
        "%s %s (%s)" % (ref(i), i["title"], HIS_YES.match(verdict(i)[1]).group(1))
        for i in later if HIS_YES.match(verdict(i)[1])])
    out += section("Put off", ["%s %s (%s)" % (ref(i), i["title"], verdict(i)[1])
                               for i in later if not HIS_YES.match(verdict(i)[1])])
    out += section("Built in the last day", ["%s %s" % (ref(b), b["title"]) for b in finished_lately(ask, his, now)])
    out += section("Pull requests that wait for his merge", ["%s: %d" % r for r in sorted(his_list.items())])
    todo = ["Bench: %s %s" % (ref(i), i["title"]) for i in benched]
    todo += ["Close: %s %s, built by %s" % (ref(i), i["title"], ref(built[key(i)])) for i in close]
    todo += ["Sort: %s %s" % (ref(i), i["title"]) for i in free if verdict(i)[0] is None]
    todo += ["Sort: %s %s (%s: put it off, and say why)" % (ref(i), i["title"], begun_in_vain(i)) for i in in_vain]
    return "\n".join([*out, "Next:", *(todo + starts + plans[:1] or ["Nothing."])])


def main(argv, ask=search, now=None):
    parser = argparse.ArgumentParser(prog="next_work.py")
    parser.add_argument("--owner", required=True)
    parser.add_argument("--order", required=True, type=lambda given: [n.strip().lower() for n in given.split(",") if n.strip()])
    try:
        opts = parser.parse_args(argv)
    except SystemExit as stop:
        return stop.code or 2
    try:
        print(report(ask, opts.owner, opts.order, now or datetime.now(timezone.utc).replace(tzinfo=None)))
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as err:
        said = " ".join((getattr(err, "stderr", None) or str(err)).split())
        print("GitHub could not be read whole (%s), so nothing is said of what comes next." % said, file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
