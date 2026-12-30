#!/usr/bin/env python3
"""The line a paid run is started with: it names the cheapest proof, and says why where this run is not it.

Run: python3 -I paid_run.py "Cheapest proof: ..."

It tests the form of the line alone. Whether the check named is in truth the cheapest is for whoever reads it.
"""
import re
import sys

FORMS = (
    "Cheapest proof: this run, of <what it proves>.",
    "Cheapest proof: <check>, which passed: <run link or command>.",
    "Cheapest proof: <check>. Not used because <why>.",
)
LINE = re.compile(r"Cheapest proof:\s*(?P<rest>\S.*)")
THIS = re.compile(r"this run, of (?P<said>.+)", re.I)
PASSED = re.compile(r"(?!this run\b)(?P<check>.+?), which passed: (?P<said>.+)", re.I)
NOT_USED = re.compile(r"(?!this run\b)(?P<check>.+?)\. Not used because (?P<said>.+)", re.I)


def read(line):
    """(form, check, said) for a line in one of the three forms: "this", "passed" or "not used". Else None."""
    found = LINE.fullmatch(line.strip())
    if not found:
        return None
    rest = found.group("rest").strip()
    for form, pattern in (("this", THIS), ("passed", PASSED), ("not used", NOT_USED)):
        match = pattern.fullmatch(rest)
        if not match:
            continue
        said = match.group("said").strip().rstrip(".").strip()
        check = match.groupdict().get("check", "this run").strip()
        unfilled = any(re.search(r"<[^<>]*>", part) for part in (check, said))
        # A reason or a claim in one word says nothing; a link or a command may be one.
        if unfilled or not said or (form != "passed" and len(said.split()) < 3):
            return None
        return form, check, said
    return None


def fault(line):
    """Why this line may not start a paid run, or "" where it may."""
    if read(line or ""):
        return ""
    return ('No paid run without the cheapest proof. Run the cheapest check that would fail without the change first, '
            'then give one of these lines: %s' % "  |  ".join(FORMS))


def main(argv):
    if len(argv) != 2:
        print('usage: python3 -I paid_run.py "Cheapest proof: ..."', file=sys.stderr)
        return 2
    said = fault(argv[1])
    print(said or argv[1].strip())
    return 1 if said else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
