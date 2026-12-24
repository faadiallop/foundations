#!/usr/bin/env python3
import datetime
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mason_cap as C  # noqa: E402
import mason_gate as G  # noqa: E402

MARK = re.compile(r"^<!-- mason-lead: (\{.*\}) -->\s*$", re.M)
WORKFLOW = "github-actions[bot]"
STAMP = "%Y-%m-%dT%H:%M:%SZ"
MODEL = re.compile(r"claude-[a-z0-9.-]{1,40}(\[\w{1,8}\])?")
REVIEW = re.compile(r"\W*review\s+#?\d+\b", re.I)
RESTARTS = 3
DEAREST_CENTS_A_MINUTE = 16
ENDINGS = {
    "by itself": "it ended by itself",
    "cut off": "it was cut off at its time limit",
    "building cap": "it reached the building cap",
    "error": "it met an error",
    "cancelled": "it was cancelled",
    "machine lost": "its machine was lost",
}


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def number_of(blueprint):
    found = re.fullmatch(r"#(\d+)", blueprint or "")
    return int(found.group(1)) if found else None


def author(comment):
    return comment.get("user") or {}


def read(comments):
    """The records, oldest first: only those that the workflow itself wrote, never one from any other hand."""
    out = []
    for c in comments:
        found = author(c).get("login") == WORKFLOW and MARK.search(c.get("body") or "")
        if found:
            try:
                out.append({**json.loads(found.group(1)), "comment": c["id"]})
            except ValueError:
                continue
    return out


def since(repo, at):
    """The records written or changed since that time, by the number of the issue they stand on."""
    out = {}
    for c in G.pages("repos/%s/issues/comments?since=%s&per_page=100" % (repo, at)) if at else []:
        out.setdefault(int(c["issue_url"].rsplit("/", 1)[1]), []).append(c)
    return {number: found for number, comments in out.items() if (found := read(comments))}


def of_run(records, run):
    return next((r for r in reversed(records) if r["run"] == run), None)


def restart_after(records):
    if not records:
        return 0
    last = records[-1]
    return min(last["restart"] + 1, RESTARTS) if last["next"] is None else last["next"]


def started_by_hand(blueprint):
    with open(os.environ["GITHUB_EVENT_PATH"]) as f:
        event = json.load(f)
    return os.environ["GITHUB_EVENT_NAME"] == "issues" and (event.get("issue") or {}).get("number") == blueprint


def counted(record):
    """What this lead used, in dollars, and whether that is an estimate. A limit of 0 means that no lead was started."""
    if record["cost"]:
        return record["cost"], False
    minutes, limit = record["minutes"], record["limit"]
    dollars = limit if minutes is None else min(DEAREST_CENTS_A_MINUTE * minutes / 100, limit)
    return round(dollars, 2), limit > 0


def used(records):
    """What all these leads used together, and how much of it is an estimate."""
    parts = [counted(r) for r in records]
    return round(sum(d for d, _ in parts), 2), round(sum(d for d, estimate in parts if estimate), 2)


def restarts_used(records):
    """The restarts of this build whose lead began: one that failed before that counts as none."""
    last = records[-1]
    return last["restart"] if last["limit"] or not last["restart"] else last["restart"] - 1


def new(run, restart, heads, ready, cap=None, limit=0):
    return {"run": run, "restart": restart, "began": now().strftime(STAMP), "ended": None, "how": None,
            "minutes": None, "turns": None, "cost": None, "models": [], "refused": None, "finished": None,
            "unsaved": [], "cap": cap, "limit": limit, "next": None, "told": None,
            "bench": None, "before": {"heads": heads, "ready": ready}}


def minutes_since(began):
    start = datetime.datetime.strptime(began, STAMP).replace(tzinfo=datetime.timezone.utc)
    return round((now() - start).total_seconds() / 60)


def how_ended(outcome, run_cancelled, minutes, limit, result):
    if result and result.get("subtype") == "error_max_budget_usd":
        return "building cap"
    if result and result.get("subtype") == "success" and not result.get("is_error"):
        return "by itself"
    if outcome == "cancelled" or outcome == "failure" and run_cancelled:
        return "cancelled"
    if outcome == "failure" and minutes >= limit:
        return "cut off"
    return "by itself" if outcome == "success" and not result else "error"


def ended(record, how, result=None, longest=None):
    result, minutes = result or {}, minutes_since(record["began"])
    cost, denials = result.get("total_cost_usd"), result.get("permission_denials")
    return {**record, "how": how, "ended": now().strftime(STAMP), "minutes": min(minutes, longest or minutes),
            "turns": result.get("num_turns"), "cost": round(cost, 2) if cost else None,
            "models": sorted(m for m in result.get("modelUsage") or {} if MODEL.fullmatch(m)),
            "refused": None if denials is None else len(denials)}


def last_result(path):
    try:
        with open(path) as f:
            return [m for m in json.load(f) if m.get("type") == "result"][-1]
    except (OSError, ValueError, IndexError, AttributeError, TypeError):
        return None


def finished(record, blueprint, issues, pulls, comments, saved):
    began = record["began"]
    return {
        "closed": sorted(t["number"] for t in G.tickets_of(blueprint, issues) if t["state"] == "closed"
                         and (t.get("closed_at") or "") >= began and t.get("state_reason") != "not_planned"),
        "saved": saved,
        "reviews": len([c for c in comments if c["created_at"] >= began and author(c).get("type") == "Bot"
                        and REVIEW.match(c["body"] or "")]),
        "ready": pull_is_ready(blueprint, pulls) and not record["before"]["ready"],
    }


def pull_is_ready(blueprint, pulls):
    return any(not p.get("draft") and (p["state"] == "open" or p.get("merged_at")) for p in G.pulls_of(blueprint, pulls))


def listed(numbers):
    return ", ".join("#%d" % n for n in numbers)


def told(record):
    did = record["finished"] or {}
    parts = []
    if did.get("closed"):
        parts.append("closed %s" % listed(did["closed"]))
    if did.get("saved"):
        parts.append("saved new commits on %s" % listed(did["saved"]))
    if did.get("reviews"):
        parts.append("%d review%s of the whole work" % (did["reviews"], "s" if did["reviews"] > 1 else ""))
    if did.get("ready"):
        parts.append("marked the pull request ready")
    return "; ".join(parts) or "nothing new"


def told_use(record):
    dollars, estimate = counted(record)
    if record["limit"] == 0:
        return "none, since %s" % ("less than $%d of the building cap was left, so no lead was started" % C.LEAST
                                   if record["how"] == "building cap" else "no lead was started")
    cost = "$%.2f" % dollars if not estimate else (
        "cost not known, counted as $%.2f, an estimate at %d cents a minute and never more than its limit" % (
            dollars, DEAREST_CENTS_A_MINUTE))
    if record["turns"] is None:
        return "not known, since it left no result: " + cost
    return "%d turns, %s, on %s, with %d calls refused" % (
        record["turns"], cost, ", ".join(record["models"]) or "a model not known", record["refused"] or 0)


def body(record):
    lines = ["**Mason lead %d** (%s), as the workflow records it" % (
        record["restart"] + 1, "restart %d of %d" % (record["restart"], RESTARTS) if record["restart"] else "the first"), "",
        "- Began: %s" % record["began"]]
    if record["cap"] and record["limit"]:
        lines += ["- May use: $%.2f, what was left of the building cap of $%.2f less $%d" % (
            record["limit"], record["cap"], C.KEPT_BACK)]
    if record["how"]:
        lines += ["- Ended: %s, after %d minutes: %s" % (record["ended"], record["minutes"], ENDINGS[record["how"]])]
        lines += ["- Use: %s" % told_use(record)]
        lines += ["- Finished: %s" % told(record)]
        lines += ["- Not saved, since GitHub refused the push: %s" % ", ".join("`%s`" % b for b in record["unsaved"])
                  ] if record["unsaved"] else []
    if record["next"] is not None:
        lines += ["- Next: %s" % ("restart %d of %d" % (record["next"], RESTARTS) if record["next"]
                                  else "no restart follows")]
    lines += ["- The build is over. The message: %s" % record["told"]] if record.get("told") else []
    lines += ["- %s" % record["bench"]] if record.get("bench") else []
    kept = {k: v for k, v in record.items() if k != "comment"}
    return "\n".join(lines + ["", "<!-- mason-lead: %s -->" % json.dumps(kept)])


def refused(what, error):
    print("record: GitHub refused %s, so nothing counts as saved there: %s" % (what, " ".join((error.stderr or "").split())),
          file=sys.stderr)


def branches(repo):
    """Mason's branches and their commits, or None where GitHub refuses to list them."""
    try:
        found = G.pages("repos/%s/git/matching-refs/heads/mason" % repo)
    except subprocess.CalledProcessError as e:
        refused("the list of branches", e)
        return None
    return {ref["ref"][len("refs/heads/"):]: ref["object"]["sha"] for ref in found}


def heads_of(blueprint, issues, found):
    if found is None:
        return None
    return {str(t["number"]): found["mason/t%d" % t["number"]] for t in G.tickets_of(blueprint, issues)
            if "mason/t%d" % t["number"] in found}


def has_new_commits(repo, base, sha):
    try:
        return json.loads(G.gh("repos/%s/compare/%s...%s?per_page=1" % (repo, base, sha)))["ahead_by"] > 0
    except subprocess.CalledProcessError as e:
        refused("to compare %s with %s" % (sha, base), e)
        return False


def saved_since(repo, blueprint, record, issues):
    found, before = branches(repo), record["before"]["heads"]
    if found is None or before is None:
        return []
    base = found.get("mason/b%d" % blueprint) or json.loads(G.gh("repos/%s" % repo))["default_branch"]
    changed = [(int(n), sha) for n, sha in heads_of(blueprint, issues, found).items()
               if before.get(n) != sha]
    return sorted(n for n, sha in changed if has_new_commits(repo, base, sha))


def look(repo, blueprint):
    return {"issues": G.pages("repos/%s/issues?state=all&per_page=100" % repo),
            "pulls": G.pages("repos/%s/pulls?state=all&per_page=100" % repo),
            "comments": G.pages("repos/%s/issues/%d/comments?per_page=100" % (repo, blueprint))}


def measure(repo, blueprint, record, seen):
    return {**record, "finished": finished(record, blueprint, seen["issues"], seen["pulls"], seen["comments"],
                                           saved_since(repo, blueprint, record, seen["issues"]))}


def open_new(repo, blueprint, run, seen, cap=None, limit=0):
    restart = 0 if started_by_hand(blueprint) else restart_after(read(seen["comments"]))
    record = new(run, restart, heads_of(blueprint, seen["issues"], branches(repo)), pull_is_ready(blueprint, seen["pulls"]),
                 cap, limit)
    made = G.gh("-X", "POST", "repos/%s/issues/%d/comments" % (repo, blueprint), "-f", "body=" + body(record))
    return {**record, "comment": json.loads(made)["id"]}


def cancelled_before_the_lead():
    return os.environ.get("STATUS") == "cancelled" and os.environ.get("LEAD", "") in ("", "skipped")


def withdraw(repo, record):
    G.gh("-X", "DELETE", "repos/%s/issues/comments/%d" % (repo, record["comment"]))


def rewrite(repo, record):
    G.gh("-X", "PATCH", "repos/%s/issues/comments/%d" % (repo, record["comment"]), "-f", "body=" + body(record))
