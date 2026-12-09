#!/usr/bin/env python3
"""The research library's two fixed steps, done the same way every run.

  python3 library.py status --repo OWNER/REPO [--no-revise]
      Works out from GitHub what this run must do, and prints one JSON object.
      Its "mode" names the job (see MODES). Reads only; never writes.
      --no-revise is for a writing run where the owner's comments are answered
      by a run of their own: it never gives the mode "revise".

  python3 library.py check-paper papers/P007-title.md [--plan PLAN.md]
      Checks a paper file's form. Prints each fault and exits 1,
      or prints "ok" with the word count and exits 0.

  python3 library.py references [--root .]
      Lists the works the framework cites, from a checkout of the library:
      each starting paper's notes and each approved paper's "## Sources".

  python3 library.py covered [--root .]
      Lists the subjects the framework already treats, from a checkout of the
      library: each starting paper's headings and each approved paper's question.
      A paper on an uncovered subject is one that none of these lines answers.

GitHub is read through the REST API with `gh api`, one call at a time,
because GraphQL is blocked in cloud sessions.
"""

import argparse
import json
import math
import re
import subprocess
import sys
from pathlib import Path

MODES = {
    "error": "Something needs the owner. Report the note in one line and end the run.",
    "conflict": "Two or more directions are labelled focus. Do nothing: report the note in one line and end the run.",
    "revise": "Answer the owner's unanswered comments, pull request by pull request.",
    "finish": "A paper branch has no pull request: open it, and end the run.",
    "write": "Write the next paper of the batch, on its own branch, and open its pull request.",
    "wait": "A batch's worth of papers awaits the owner's review. End the run without writing.",
}

DEFAULT_BATCH_SIZE = 5
PAPER_FILE = re.compile(r"^papers/(P\d{3,})[^/]*\.md$")
PAPER_BRANCH = re.compile(r"^batch-(\d+)/(P\d{3,})(?:-[\w.-]*)?$")
FOCUS = "focus"  # the label that puts every new paper in one direction
DIRECTION = re.compile(r"Direction:\**\s*#(\d+)", re.I)
FIELD = r"^\s*\**{}:\**\s*(.+?)\s*$"


def body_field(body, name):
    """The text after a line such as **Question:** in a pull request body."""
    m = re.search(FIELD.format(name), body or "", re.I | re.M)
    return m.group(1) if m else ""
ANSWERED = re.compile(r"<!--\s*answered:\s*([^>]*?)\s*-->", re.I)
DECLINED_SHOWN = 30
TERRITORIES = ("new", "angle", "correction")  # an uncovered subject; a new question in a covered field; a clash
NEW_SHARE = 0.5  # at least this share of each batch goes to uncovered subjects


class NotFound(Exception):
    pass


class RateLimited(Exception):
    pass


def gh(path, paginate=False, raw=False):
    """GET one REST path through `gh api`. Raises NotFound or RateLimited."""
    cmd = ["gh", "api", path]
    if paginate:
        cmd += ["--paginate", "--slurp"]
    if raw:
        cmd += ["-H", "Accept: application/vnd.github.raw"]
    done = subprocess.run(cmd, capture_output=True, text=True)
    if done.returncode != 0:
        code = re.search(r"\(HTTP (\d{3})\)", done.stderr)
        code = code.group(1) if code else ""
        if code == "404":
            raise NotFound(path)
        if code == "429" or (code == "403" and "rate limit" in (done.stdout + done.stderr).lower()):
            raise RateLimited(path)
        raise RuntimeError(f"gh api {path} failed: {done.stderr.strip() or done.stdout.strip()}")
    if raw:
        return done.stdout
    data = json.loads(done.stdout or "null")
    if paginate:  # --slurp gives a list of pages
        return [item for page in data for item in (page if isinstance(page, list) else [page])]
    return data


def plan_settings(text):
    """Batch size and length range from PLAN.md's Settings lines."""
    size = re.search(r"^\s*[-*]?\s*Batch size:\s*(\d+)", text or "", re.I | re.M)
    length = re.search(
        r"^\s*[-*]?\s*Length:\s*([\d,]+)\s*(?:-|–|—|to)\s*([\d,]+)\s*words", text or "", re.I | re.M
    )
    return {
        "batch_size": int(size.group(1)) if size else DEFAULT_BATCH_SIZE,
        "length": [int(length.group(1).replace(",", "")), int(length.group(2).replace(",", ""))]
        if length
        else None,
    }


def from_app(item):
    return bool(item.get("performed_via_github_app"))


def owner_comments(api, repo, pull, owner):
    """The owner's own comments on a pull request (the conversation tab), oldest first."""
    return [c for c in api(f"repos/{repo}/issues/{pull}/comments", paginate=True)
            if c["user"]["login"] == owner and not from_app(c)]


def owner_items(api, repo, pull, owner):
    """The owner's own comments and reviews on a pull request, each with a stable key."""
    items = []
    for c in owner_comments(api, repo, pull, owner):
        items.append({"key": f"ic-{c['id']}", "kind": "comment", "at": c["created_at"],
                      "body": c["body"], "url": c["html_url"]})
    for c in api(f"repos/{repo}/pulls/{pull}/comments", paginate=True):
        if c["user"]["login"] == owner and not from_app(c):
            items.append({"key": f"rc-{c['id']}", "kind": "line comment", "at": c["created_at"],
                          "body": c["body"], "path": c.get("path"), "line": c.get("line"),
                          "url": c["html_url"]})
    for r in api(f"repos/{repo}/pulls/{pull}/reviews", paginate=True):
        if r["user"]["login"] == owner and (r.get("body") or "").strip():
            items.append({"key": f"rv-{r['id']}", "kind": "review", "at": r.get("submitted_at"),
                          "body": r["body"], "url": r["html_url"]})
    return items


def answered_keys(api, repo, pull):
    """Keys listed in the agent's replies as <!-- answered: ic-1, rc-2 -->."""
    keys = set()
    for c in api(f"repos/{repo}/issues/{pull}/comments", paginate=True):
        if from_app(c):
            for found in ANSWERED.findall(c["body"] or ""):
                keys.update(k.strip() for k in found.split(",") if k.strip())
    return keys


def unanswered(api, repo, pull, owner, branch):
    done = answered_keys(api, repo, pull)
    return [{**i, "pull": pull, "branch": branch}
            for i in owner_items(api, repo, pull, owner) if i["key"] not in done]


def listing(api, repo, path, ref):
    try:
        return [e for e in api(f"repos/{repo}/contents/{path}?ref={ref}") if e["type"] == "file"]
    except NotFound:
        return []


def open_issues(api, repo, label):
    """Open issues (not pull requests) carrying a label."""
    found = api(f"repos/{repo}/issues?state=open&labels={label}&per_page=100", paginate=True)
    return [i for i in found if "pull_request" not in i]


def directions(api, repo, papers):
    """The owner's open directions, each with when a paper last followed it."""
    out = []
    for i in open_issues(api, repo, "direction"):
        served = [x["batch"] for x in papers if i["number"] in x["directions"]]
        out.append({"number": i["number"], "title": i["title"], "body": i["body"] or "",
                    "url": i["html_url"], "created_at": i["created_at"],
                    "last_batch": max(served, default=0)})
    return out


def pr_state(pr):
    if pr["state"] == "open":
        return "open"
    return "merged" if pr.get("merged_at") else "closed"


def status(api, repo, revise=True):
    out = {"repo": repo, "mode": None, "note": ""}
    try:
        info = api(f"repos/{repo}")
    except NotFound:
        return {**out, "mode": "error", "note": f"Cannot reach {repo}: attach it to the session."}
    owner, base = info["owner"]["login"], info["default_branch"]
    out["owner"], out["default_branch"] = owner, base

    # A focus puts every new paper in one direction. Two or more contradict each other,
    # and only the owner can say which he means, so the run does nothing.
    focus = open_issues(api, repo, FOCUS)
    if len(focus) > 1:
        names = ", ".join(f"#{i['number']}" for i in sorted(focus, key=lambda i: i["number"]))
        return {**out, "mode": "conflict",
                "note": f"Issues {names} are all labelled {FOCUS}: remove the label from all but one, "
                        f"and the next run goes on. Nothing was done."}

    try:
        plan = api(f"repos/{repo}/contents/PLAN.md?ref={base}", raw=True)
    except NotFound:
        plan = ""
    out.update(plan_settings(plan))
    size = out["batch_size"]

    pulls = api(f"repos/{repo}/pulls?state=all&per_page=100", paginate=True)

    if not listing(api, repo, "framework/starting", base):
        return {**out, "mode": "error",
                "note": "No starting papers: add them under framework/starting/."}

    papers = []  # one entry per paper pull request, any state
    for p in pulls:
        m = PAPER_BRANCH.match(p["head"]["ref"])
        if m:
            papers.append({"batch": int(m.group(1)), "id": m.group(2), "pull": p["number"],
                           "url": p["html_url"], "branch": p["head"]["ref"], "title": p["title"],
                           "state": pr_state(p), "body": p["body"] or "",
                           "directions": {int(d) for d in DIRECTION.findall(p["body"] or "")},
                           "territory": (body_field(p["body"], "Territory").split() or [""])[0].lower()})
    open_papers = [x for x in papers if x["state"] == "open"]

    branches = api(f"repos/{repo}/branches?per_page=100", paginate=True)
    with_pull = {p["head"]["ref"] for p in pulls}
    orphans = [b["name"] for b in branches
               if PAPER_BRANCH.match(b["name"]) and b["name"] not in with_pull]

    # The cap is the papers awaiting review: merged and closed papers no longer count against it.
    waiting = len(open_papers) >= size
    n = max((x["batch"] for x in papers), default=0)
    members = [x for x in papers if x["batch"] == n]
    if n == 0 or (len(members) >= size and not waiting):
        n, members = n + 1, []  # the last batch has all its papers: a new one begins
    out["batch"] = {
        "number": n,
        "written": len(members),
        "papers": [{"id": x["id"], "pull": x["pull"], "url": x["url"], "state": x["state"],
                    "direction": min(x["directions"]) if x["directions"] else None} for x in members],
    }

    ids = [int(m.group(1)[1:]) for f in listing(api, repo, "papers", base)
           if (m := PAPER_FILE.match("papers/" + f["name"]))]
    ids += [int(x["id"][1:]) for x in papers]
    ids += [int(PAPER_BRANCH.match(b).group(2)[1:]) for b in orphans]
    out["next_id"] = f"P{(max(ids) + 1 if ids else 1):03d}"

    # Each open direction gets at least one paper a batch, least recently served first,
    # and each batch keeps at least one paper of the agent's own choosing.
    given = directions(api, repo, papers)
    due = sorted((d for d in given if d["last_batch"] < n), key=lambda d: (d["last_batch"], d["created_at"]))
    own = sum(1 for x in members if not x["directions"])
    room = size - len(members)
    nxt = due[0] if due and (room > 1 or own >= 1) else None
    # At least half of each batch goes to uncovered subjects; the rest may be angles, corrections or directions.
    owed = max(0, math.ceil(size * NEW_SHARE) - sum(1 for x in members if x["territory"] == "new"))
    if focus:  # every paper follows the focus; the batch's other quotas give way to it
        f = focus[0]
        nxt = {"number": f["number"], "title": f["title"], "body": f["body"] or "", "url": f["html_url"]}
        owed = 0
    out["new_territory_owed"] = owed
    out["next_territory"] = "new" if owed and owed >= room else "any"
    out["focus"] = nxt["number"] if focus else None
    out["directions"] = [{k: d[k] for k in ("number", "title", "url", "last_batch")} for d in given]
    out["next_direction"] = {k: nxt[k] for k in ("number", "title", "body", "url")} if nxt else None

    # Papers awaiting review: a new paper must not take up the same question or thesis.
    out["open_papers"] = [{"id": x["id"], "pull": x["pull"], "title": x["title"],
                           "question": body_field(x["body"], "Question"),
                           "thesis": body_field(x["body"], "Thesis")} for x in open_papers]

    out["unanswered"] = []
    for x in open_papers:
        out["unanswered"] += unanswered(api, repo, x["pull"], owner, x["branch"])
    if out["unanswered"] and revise:
        out["mode"] = "revise"
        return out
    if orphans:
        out["mode"], out["orphan_branches"] = "finish", orphans
        out["note"] = f"{orphans[0]} has no pull request: a run was cut off before opening it."
        return out
    if waiting:
        out["mode"] = "wait"
        return out

    declined = [x for x in papers if x["state"] == "closed"][-DECLINED_SHOWN:]
    out["declined"] = [{"pull": x["pull"], "title": x["title"], "url": x["url"],
                        "owner_said": [c["body"] for c in owner_comments(api, repo, x["pull"], owner)]}
                       for x in declined]
    out["mode"] = "write"
    return out


# ---- check-paper ----------------------------------------------------------

REQUIRED = ["id", "title", "batch", "slot", "question", "thesis"]
PLACEHOLDER = re.compile(r"\b(TODO|TBD|XXX)\b|\[(citation needed|cite)\]", re.I)


def front_matter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None, text
    fields = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip()
    return fields, text[m.end():]


def check_paper(path, plan_text=""):
    faults = []
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    fields, body = front_matter(text)
    if fields is None:
        return ["No front matter: the file must open with a --- block (references/library.md)."], 0
    for key in REQUIRED:
        if not fields.get(key):
            faults.append(f"Front matter lacks `{key}`.")
    territory = fields.get("territory", "")
    if territory and territory not in TERRITORIES:
        faults.append(f"territory `{territory}` must be one of: {', '.join(TERRITORIES)}.")
    pid = fields.get("id", "")
    if pid and not re.fullmatch(r"P\d{3,}", pid):
        faults.append(f"id `{pid}` is not of the form P007.")
    if pid and not path.name.startswith(pid + "-"):
        faults.append(f"File name {path.name} must start with `{pid}-`.")
    if not re.search(r"^# \S", body, re.M):
        faults.append("No title heading (`# Title`).")
    if not re.search(r"^## Notes\s*$", body, re.M | re.I):
        faults.append("No `## Notes` section at the end.")
    defs = set(re.findall(r"^\[\^([^\]]+)\]:", body, re.M))
    refs = set(re.findall(r"\[\^([^\]]+)\]", re.sub(r"^\[\^[^\]]+\]:", "", body, flags=re.M)))
    for r in sorted(refs - defs):
        faults.append(f"Footnote [^{r}] is cited but never defined.")
    for d in sorted(defs - refs):
        faults.append(f"Footnote [^{d}] is defined but never cited.")
    for m in PLACEHOLDER.finditer(body):
        faults.append(f"Placeholder left in the text: {m.group(0)!r}.")
    words = len(re.findall(r"\b[\w’']+\b", body))
    length = plan_settings(plan_text)["length"]
    if length and not (length[0] <= words <= length[1]):
        faults.append(f"{words} words; PLAN.md sets {length[0]}–{length[1]}.")
    notes = path.parent.parent / "notes" / f"{pid}.md"
    if pid and not notes.exists():
        faults.append(f"No research notes at notes/{pid}.md.")
    elif pid:
        ntext = notes.read_text(encoding="utf-8")
        for head in ("## Claims", "## Witnesses", "## Sources"):
            if not re.search(rf"^{head}\b", ntext, re.M):
                faults.append(f"notes/{pid}.md lacks a `{head}` section.")
    return faults, words


def references(root):
    """Works cited by the framework: starting papers' notes, approved papers' sources."""
    root = Path(root)
    lines = []
    for paper in sorted((root / "framework" / "starting").glob("*.md")):
        notes = re.findall(r"^\[\^[^\]]+\]:\s*(.+)$", paper.read_text(encoding="utf-8"), re.M)
        if notes:
            lines.append(f"## {paper.relative_to(root)}")
            lines += [f"- {n}" for n in notes]
        else:
            lines.append(f"## {paper.relative_to(root)} (cites its sources in the text)")
    for note_file in sorted((root / "notes").glob("P*.md")):
        if not list((root / "papers").glob(note_file.stem + "-*.md")):
            continue  # notes of a paper not in this checkout
        text = note_file.read_text(encoding="utf-8")
        m = re.search(r"^## Sources\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
        if m and m.group(1).strip():
            lines.append(f"## {note_file.relative_to(root)}")
            lines += [l for l in m.group(1).strip().splitlines() if l.strip()]
    return "\n".join(lines)


def covered(root):
    """Subjects the framework treats: starting papers' headings, approved papers' questions."""
    root = Path(root)
    lines = []
    for paper in sorted((root / "framework" / "starting").glob("*.md")):
        heads = re.findall(r"^#{1,3}\s+(\S.*?)\s*$", paper.read_text(encoding="utf-8"), re.M)
        lines.append(f"## {paper.relative_to(root)}")
        lines += [f"- {h}" for h in heads if h.lower() != "notes"]
    for paper in sorted((root / "papers").glob("P*.md")):
        fields, _ = front_matter(paper.read_text(encoding="utf-8"))
        if fields:
            lines.append(f"## {paper.relative_to(root)}")
            lines.append(f"- {fields.get('question', fields.get('title', ''))}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("status")
    s.add_argument("--repo", required=True, help="OWNER/REPO of the research library")
    s.add_argument("--no-revise", dest="revise", action="store_false",
                   help="never give the mode revise: the owner's comments have a run of their own")
    c = sub.add_parser("check-paper")
    c.add_argument("paper")
    c.add_argument("--plan", help="PLAN.md, for the length range")
    r = sub.add_parser("references")
    r.add_argument("--root", default=".", help="a checkout of the library")
    v = sub.add_parser("covered")
    v.add_argument("--root", default=".", help="a checkout of the library")
    args = ap.parse_args(argv)

    if args.cmd == "covered":
        print(covered(args.root))
        return 0

    if args.cmd == "references":
        print(references(args.root))
        return 0

    if args.cmd == "status":
        try:
            result = status(gh, args.repo, revise=args.revise)
        except RateLimited as e:
            result = {"repo": args.repo, "mode": "error",
                      "note": f"GitHub rate limit at {e}: end the run; the next run tries again."}
        result["do"] = MODES[result["mode"]]
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    plan = Path(args.plan).read_text(encoding="utf-8") if args.plan else ""
    faults, words = check_paper(args.paper, plan)
    if faults:
        print("\n".join(faults))
        return 1
    print(f"ok: {words} words")
    return 0


if __name__ == "__main__":
    sys.exit(main())
