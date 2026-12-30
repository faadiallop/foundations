#!/usr/bin/env python3
"""Write Mason's verdict as the last line of an idea's text, and leave the owner's words as he gave them.

Usage: python3 -I sort_idea.py OWNER/REPO#N "taken. Fault, small."
       python3 -I sort_idea.py OWNER/REPO#N "taken. Medium, frees #7: the first part alone."
       python3 -I sort_idea.py OWNER/REPO#N "later. Until #12 is released."
       python3 -I sort_idea.py OWNER/REPO#N --claim
The new verdict takes the place of an older one, and an idea that was closed is opened again. A verdict that next_work.py
could not read is refused, and nothing is written. With --claim it adds to the verdict that the idea is being planned from now
on, so that no other session plans it; it leaves with status 4 where another one is, or where two claims came to nothing.
"""
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from next_work import FIRST, SIZES, STAMP, VERDICT, begun_in_vain, being_planned, verdict  # noqa: E402

REF = re.compile(r"^([\w.-]+/[\w.-]+)#(\d+)$")
WORD = r"(?:first|fault|core|%s|frees (?:[\w.-]+/[\w.-]+)?#\d+|for [\w.-]*\w)" % "|".join(SIZES)
RANKED = re.compile(r"^%s(?:[.,] %s)*(?:\.|: \S.*)$" % (WORD, WORD), re.I)
FORMS = {"taken": '"taken. " and one of small, medium or large, with any of fault, core, frees #N and for REPO beside it, or '
                  '"taken. First." alone, and after a colon what part is taken',
         "later": '"later. Until ..." with what it waits for'}


def github(path, sent=None):
    args = ["gh", "api", path] if sent is None else ["gh", "api", "-X", "PATCH", path, "--input", "-"]
    return json.loads(subprocess.run(args, input=json.dumps(sent) if sent else None, capture_output=True, text=True, check=True,
                                     timeout=120).stdout)


def fault_of(said):
    """What is wrong with this verdict, or None."""
    kind, _, rest = said.partition(". ")
    if kind not in FORMS or "\n" in said:
        return "write %s, or %s, on one line" % (FORMS["taken"], FORMS["later"])
    if kind == "later":
        return None if re.match(r"until \S+ \S", rest, re.I) else "write " + FORMS["later"]
    ranked = rest.split(":")[0]
    sizes = [w for w in re.findall(r"\w+", ranked.lower()) if w in SIZES]
    fine = RANKED.match(rest) and (len(sizes) == 1 or not sizes and FIRST.match(rest))
    return None if fine else "write " + FORMS["taken"]


def with_verdict(body, said):
    kept = [line for line in (body or "").split("\n") if not VERDICT.match(line.rstrip("\r"))]
    return "\n".join(kept).rstrip() + "\n\nMason: " + said


def claimed(issue, now):
    """The verdict with a claim on it, or the status and the reason why this idea cannot be claimed."""
    kind, rest = verdict(issue)
    if kind != "taken" or issue["state"] != "open":
        return None, (2, "it is not taken, so sort it first")
    if being_planned(issue, now) or begun_in_vain(issue):
        return None, (4, "leave it: " + (being_planned(issue, now) or begun_in_vain(issue)))
    return "taken. %s Planning since %s." % (rest, now.strftime(STAMP)), None


def main(argv, ask=github, now=None):
    def stop(status, said):
        print("sort_idea: " + said, file=sys.stderr)
        return status
    ref = REF.match(argv[0]) if len(argv) == 2 else None
    said = argv[1] if ref else None
    fault = "give OWNER/REPO#N, and the verdict in quotes or --claim" if not ref else said != "--claim" and fault_of(said)
    if fault:
        return stop(2, fault)
    path = "repos/%s/issues/%s" % ref.groups()
    try:
        issue = ask(path)
        if "pull_request" in issue or "mason-idea" not in {label["name"] for label in issue["labels"]}:
            return stop(2, "%s is no idea (it lacks the label mason-idea)" % argv[0])
        if said == "--claim":
            said, refusal = claimed(issue, now or datetime.now(timezone.utc).replace(tzinfo=None))
            if refusal:
                return stop(*refusal)
        ask(path, {"body": with_verdict(issue["body"], said), **({} if issue["state"] == "open" else {"state": "open"})})
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as err:
        why = " ".join((getattr(err, "stderr", None) or str(err)).split())
        return stop(3, "GitHub did not take it (%s)" % why)
    print("%s Mason: %s" % (argv[0], said))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
