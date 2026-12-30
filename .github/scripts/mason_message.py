#!/usr/bin/env python3
"""The one message that says how a build ended, what it used and what he can do."""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mason_cap as C  # noqa: E402
import mason_gate as G  # noqa: E402
import mason_record as R  # noqa: E402

LEFT = {
    "restarts": "the third restart ended before the work was done",
    "nothing": "the last restart finished nothing new",
    "failed": "the last restart failed before its lead began",
    "token": "the next lead could not be started, since this repository has no Actions secret `MASON_START_TOKEN`",
    "refused": "GitHub refused the start of the next lead three times",
}

ANSWERED = {"cap", "restarts", "nothing", "refused"}
ITSELF = ("- You need do nothing, unless a comment on the bench names you: Mason's scheduled run answers the rest by your "
          "standing word.")


def both(names):
    return " and ".join([", ".join(names[:-1]), names[-1]] if names[1:] else names)


def pull_to_tell(blueprint, pulls, records=()):
    """The open pull request of the build, or the one that this build merged; None where there is neither."""
    began = next((r["began"] for r in reversed(records) if not r["restart"]), None)
    found = G.pulls_of(blueprint, pulls)
    return next((p for p in found if p["state"] == "open"), None) or next(
        (p for p in found if began and (p.get("merged_at") or "") >= began), None)


def open_blockers(ticket, issues, elsewhere_closed):
    state = {i["number"]: i["state"] for i in issues}
    return ["#%d" % n for n in G.blocked_by(ticket["body"]) if state.get(n) != "closed"] + [
        ref for ref in G.other_repo_blockers(ticket["body"]) if not elsewhere_closed(ref)]


def unfinished(tickets, issues, pull, saved, elsewhere_closed):
    out = []
    for t in tickets:
        if t["state"] == "open":
            waits = open_blockers(t, issues, elsewhere_closed)
            notes = [*(["on the bench"] if G.BENCH in G.names(t) else []), *(["waits on %s" % both(waits)] if waits else []),
                     *(["its saved work is kept"] if t["number"] in saved else [])]
            out.append("#%d%s" % (t["number"], " (%s)" % "; ".join(notes) if notes else ""))
    if not pull or pull["state"] == "open":
        out.append("the merge" if pull and not pull.get("draft") else "the last review and the merge")
    return ", ".join(out) or "nothing"


def use(records, cap):
    dollars, estimate = R.used(records)
    of = "$%.2f of its %s building cap" % (dollars, C.money(cap)) if cap else "$%.2f; the workflow has no building cap to go by" % dollars
    return of + ("; $%.2f of it is an estimate, at %d cents a minute, for a lead that left no cost" % (
        estimate, R.DEAREST_CENTS_A_MINUTE) if estimate else "")


def ending(blueprint, why, records, issues, pulls, elsewhere_closed):
    """How this build ended, and what he can do, from GitHub's state first and the last lead's end second."""
    here, last, pull = "#%d" % blueprint, records[-1], pull_to_tell(blueprint, pulls, records)
    issue = next(i for i in issues if i["number"] == blueprint)
    still_open = [t for t in G.tickets_of(blueprint, issues) if t["state"] == "open"]
    go_on = "take `%s` off %s to go on from the work saved, with three restarts anew" % (G.BENCH, here)
    if why == "cap":
        used = R.used(records)[0]
        too_little = ". No lead starts with less than $%d of it left" % C.LEAST if C.reached(last["cap"], used) else ""
        return "reached its building cap of %s and stopped with work left%s" % (C.money(last["cap"]), too_little), C.asked(
            "Change the line in the text of %s to that, or to your own number, from your own account." % here,
            len(still_open), used, C.unbench(G.BENCH, here, "go on from what is done"))
    if why in LEFT:
        said = "stopped with work left: %s" % LEFT[why]
        first = {"token": "add that secret, then ", "failed": "read in the Actions tab why the run failed, then "}.get(why, "")
        plain = last["how"] == "by itself" or why == "failed"
        return (said if plain else "%s. Its last lead: %s" % (said, R.ENDINGS[last["how"]])), first + go_on
    if pull and pull["state"] != "open":
        return "is merged, in pull request #%d" % pull["number"], "nothing is needed"
    also = "It was cancelled while its lead was at work" if last["how"] == "cancelled" else ""
    if G.has_work(blueprint, issues, pulls, elsewhere_closed) and also:
        return "was cancelled while its lead was at work", go_on
    said, can = waiting(here, issue, still_open, issues, pull, G.pulls_of(blueprint, pulls), elsewhere_closed)
    if also and why:
        also, can = also + ", so %s is on the bench too" % here, "%s. After that, %s" % (can, go_on)
    return ". ".join([said, *([also] if also else [])]), can


def waiting(here, issue, still_open, issues, pull, pulls, elsewhere_closed):
    """How a build with no work ready stands, and what he can do."""
    by_hand = "start the `Mason` workflow by hand"
    if issue["state"] == "closed":
        return ("stopped with work left: its blueprint's issue was closed",
                "nothing, if you meant to drop it; to go on, open %s again and %s" % (here, by_hand))
    if pull and not pull.get("draft"):
        return ("is ready and waits for your yes: pull request #%d is marked ready" % pull["number"],
                "read it, then merge pull request #%d or tell Mason to" % pull["number"])
    benched = ["#%d" % i["number"] for i in [*still_open, issue] if G.BENCH in G.names(i)]
    if benched:
        return ("waits for your answer on %s" % both(benched),
                "read the comment there that recommends an answer, give yours to Mason or write it there, and take `%s` off "
                "%s, last" % (G.BENCH, both(benched)))
    mine = {"#%d" % t["number"] for t in still_open}
    blockers = sorted({b for t in still_open for b in open_blockers(t, issues, elsewhere_closed)} - mine)
    if blockers:
        return ("waits on another issue: %s" % both(blockers),
                "nothing, where a Mason build closes it: that starts this build again; where you close it by hand, " + by_hand)
    shut = next((p for p in pulls if p["state"] != "open"), None)
    if shut:
        return ("stopped with work left: pull request #%d was closed without a merge" % shut["number"],
                "open it again, or close %s to drop the work" % here)
    return "stopped with work left", by_hand


def answers_itself(blueprint, why, issues, pull):
    """Whether the scheduled run can answer this stop: one of its own limits, or work that a lead put on the bench."""
    if why or pull and not pull.get("draft"):
        return why in ANSWERED
    return any(G.BENCH in G.names(i) for i in issues if i["number"] == blueprint and i["state"] == "open") or any(
        G.BENCH in G.names(t) for t in G.tickets_of(blueprint, issues) if t["state"] == "open")


def write(owner, blueprint, said, can, issues, pull, records, restarts, cap, elsewhere_closed, itself=False):
    """The whole message. A blueprint of another repository keeps no records here, so nothing is counted for it."""
    abroad = isinstance(blueprint, str)
    tickets = [i for i in issues if (G.other_blueprint_of(i) or "").lower() == blueprint.lower()] if abroad else (
        G.tickets_of(blueprint, issues))
    saved = {n for r in records for n in (r["finished"] or {}).get("saved", [])}
    done = [t["number"] for t in tickets if t["state"] == "closed" and t.get("state_reason") != "not_planned"]
    return "\n".join([
        "@%s: the build of blueprint %s %s." % (owner, blueprint if abroad else "#%d" % blueprint, said), "",
        "- Unfinished: %s" % unfinished(tickets, issues, pull, saved, elsewhere_closed),
        "- Done: %s" % (R.listed(sorted(done)) or "no ticket yet"),
        *([] if abroad else ["- Restarts: %d of %d used" % (restarts, R.RESTARTS), "- Used by all its leads: %s" % use(records, cap)]),
        *([ITSELF] if itself else []),
        "- What you can do: %s." % can.rstrip(".")])


def on_the_bench(owner, said, can):
    """Why an issue is on the bench, naming him with no `@`, since the message on the pull request has called him."""
    return "On the bench, for `%s` to answer: the build %s. What you can do: %s." % (owner, said, can.rstrip("."))


def post(repo, places, text):
    """Comment on the first of these that takes it. Gives that comment's address and place, or None for both."""
    for number in places:
        try:
            made = G.gh("-X", "POST", "repos/%s/issues/%d/comments" % (repo, number), "-f", "body=" + text)
            return json.loads(made)["html_url"], number
        except subprocess.CalledProcessError as e:
            print("message: GitHub refused the comment on #%d: %s" % (number, " ".join((e.stderr or "").split())),
                  file=sys.stderr)
    return None, None


def tell(repo, issue, pull, text):
    return post(repo, [*([pull["number"]] if pull else []), issue], text)
