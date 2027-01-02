#!/usr/bin/env python3
"""File a field's seated reference file as ready Mason work.

Usage: python3 -I file_field.py --field NAME --seat A --seat B --seat C [--repo OWNER/REPO]
                                [--dry-run] [--issues FILE]
A dry run makes no call and prints the calls it would make. --issues reads the open
blueprint issues from a JSON file in place of asking GitHub.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_tickets  # noqa: E402

REPO = "faadiallop/foundations"
STEP = "Building a file on three seats"


def title_of(field):
    return "Seated file: %s" % " ".join(field.split())


def draft(field, seats):
    """Return the blueprint and its one ticket, each as text."""
    seat_list = "; ".join(seats)
    slice_text = """### T1: Build the seated file for %(field)s
Blocked by: none

- **No decision.**
  - **C1.** One pull request adds one new reference file for %(field)s, built on the seats %(seats)s, and that file's row in the domain table of the domain-principles `SKILL.md`, and changes nothing else.
    - C1: tested through the repo's checks (scope and seats), run by `python3 -I checks/verify.py`.
  - **C2.** The file follows the seat procedure of the repo's instructions: a `Seats:` line, each point ending with who holds it, rulings settled in the file, and its sources.
    - C2: tested through the seats check.
  - **C3.** The pull request says whether the merge rule in the domain-principles `SKILL.md` keeps its merge for the owner's yes, and why.
    - C3: tested through the reviewer's reading.
""" % {"field": field, "seats": seat_list}
    blueprint = """# %(title)s
Idea: none

## What and why
%(field)s has no reference file in the domain principles. A session worked it from three seats (%(seats)s). This builds its seated file in one pull request.

New cost: $0
Building cap: $14

## Outside parts
- None.

## Slices

%(slice)s""" % {"title": title_of(field), "field": field, "seats": seat_list, "slice": slice_text}
    ticket = """## What to build
Build the seated reference file for the field %(field)s from the seats %(seats)s. Follow the seat procedure in the repo's instructions (CLAUDE.md, "%(step)s"). Add the file and its row in the domain table of the domain-principles SKILL.md in one pull request. Merge it, or leave it for the owner's yes, by the merge rule there.

%(slice)s
## Blocked by

- none
""" % {"field": field, "seats": seat_list, "step": STEP, "slice": slice_text}
    return blueprint, ticket


def open_request(issues, field):
    """The open issue that already asks for this field's file, or None."""
    want = title_of(field).casefold()
    for issue in issues:
        if issue.get("state", "open") == "open" and " ".join(issue.get("title", "").split()).casefold() == want:
            return issue
    return None


def gh_api(method, path, payload=None):
    cmd = ["gh", "api", "-X", method, path]
    if payload is not None:
        cmd += ["--input", "-"]
    run = subprocess.run(cmd, input=json.dumps(payload) if payload is not None else None,
                         capture_output=True, text=True, check=True, timeout=120)
    return json.loads(run.stdout or "null")


def calls(repo, blueprint, ticket, title, field, number=None, ticket_number=None):
    bp = "#%s" % number if number else "the blueprint"
    return [
        ("POST", "repos/%s/issues" % repo, {"title": title, "body": blueprint, "labels": ["mason-blueprint"]}),
        ("POST", "repos/%s/issues" % repo, {"title": "Build the seated file for %s" % field,
                                           "body": "Blueprint: %s\n\n%s" % (bp, ticket), "labels": ["mason-ticket"]}),
        ("POST", "repos/%s/issues/%s/comments" % (repo, number or "<blueprint>"),
         {"body": "Tickets: #%s" % (ticket_number or "<ticket>")}),
        ("POST", "repos/%s/issues/%s/labels" % (repo, number or "<blueprint>"), {"labels": ["mason-ready"]}),
    ]


def main(argv, gh=gh_api):
    parser = argparse.ArgumentParser(prog="file_field.py")
    parser.add_argument("--field", required=True)
    parser.add_argument("--seat", action="append", default=[])
    parser.add_argument("--repo", default=REPO)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--issues")
    try:
        opts = parser.parse_args(argv)
    except SystemExit as stop:
        return stop.code or 2
    field, seats = " ".join(opts.field.split()), [" ".join(s.split()) for s in opts.seat]
    if len(seats) != 3 or len(set(s.casefold() for s in seats)) != 3 or not all(seats):
        print("give three seats, each different: --seat A --seat B --seat C", file=sys.stderr)
        return 2
    blueprint, ticket = draft(field, seats)
    faults = check_tickets.check(blueprint, {"T1": ticket})
    if faults:
        print("\n".join(faults), file=sys.stderr)
        return 1
    title = title_of(field)
    lookup = ("GET", "repos/%s/issues?state=open&labels=mason-blueprint&per_page=100" % opts.repo, None)
    try:
        if opts.issues:
            issues = json.loads(Path(opts.issues).read_text(encoding="utf-8"))
        elif opts.dry_run:
            print("%s %s" % lookup[:2])
            issues = []
        else:
            issues = gh(*lookup)
        found = open_request(issues, field)
        if found:
            print("filed nothing: #%s is already open for %s" % (found["number"], field))
            return 0
        if opts.dry_run:
            for method, path, payload in calls(opts.repo, blueprint, ticket, title, field):
                print("%s %s %s" % (method, path, json.dumps(payload, ensure_ascii=False)))
            return 0
        made = gh(*calls(opts.repo, blueprint, ticket, title, field)[0])
        number = made["number"]
        step = calls(opts.repo, blueprint, ticket, title, field, number)
        filed = gh(*step[1])
        step = calls(opts.repo, blueprint, ticket, title, field, number, filed["number"])
        gh(*step[2])
        gh(*step[3])
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as err:
        print("GitHub could not be reached (%s): %s has no file, and nothing was filed. Tell the owner."
              % (err, field), file=sys.stderr)
        return 3
    print("filed blueprint #%s and ticket #%s for %s, marked mason-ready" % (number, filed["number"], field))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
