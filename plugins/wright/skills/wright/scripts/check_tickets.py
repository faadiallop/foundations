"""Checks a blueprint's ticket drafts before any of them is filed.

  python3 -I check_tickets.py BLUEPRINT.md T1.md [T2.md ...]

Prints each fault and exits 1, or prints "ok" with the counts and exits 0.
A file that cannot be read, or a call without both kinds of file, exits 2.
Reads the files named and nothing else.

What it holds the drafts to, in the slice form:

  - the blueprint is "## What and why", then slices, each "### T1: title",
    with a line "Blocked by: ...", an optional "Pick: <link>" line, and
    its decisions, each as "- **D1.** the decision. Reason: one line.", or
    "- **No decision.**", with the criteria beneath, each as "- **C1.** text",
    and under each criterion its line "- C1: tested through <what>";
  - the blueprint has no "## Decisions", "## Criteria" or "## Where each
    criterion is tested" section: those live in the slices;
  - criteria run C1, C2 and so on with none missing, each in exactly one
    slice, each with its "tested through" line; each decision has a criterion
    beneath it, and one decision number never has different words in two slices;
  - every slice has a criterion, and a ticket draft T1.md carries slice T1
    whole, word for word, so a ticket whose slice differs covers nothing,
    since the builder reads only the ticket and the owner approved only the
    blueprint;
  - where a slice has a "Pick: <link>" line, some ticket has that same line;
  - a ticket says what to build and what blocks it, names only tickets that
    are among the drafts (or an issue in another repo, as owner/repo#N), and waits on itself neither directly nor in a ring.
"""

import re
import sys
from pathlib import Path

HEADING = re.compile(r"^(#{2,3})\s+(.+?)\s*$")
SLICE_HEADING = re.compile(r"^###\s+(T[1-9]\d*):\s*\S")
DECISION = re.compile(r"^\s*[-*]\s+\*\*(D[1-9]\d*)\.\*\*\s+(\S.*?)\s*$")
NO_DECISION = re.compile(r"^\s*[-*]\s+\*\*No decision\.\*\*\s*$", re.I)
CRITERION = re.compile(r"^\s*[-*]\s+\*\*(C[1-9]\d*)\.\*\*\s+(\S.*?)\s*$")
TICKET_NAME = re.compile(r"^T[1-9]\d*$")
TICKET_REF = re.compile(r"\bT[1-9]\d*\b")
OTHER_REPO = re.compile(r"(?<![\w./-])[\w.-]+/[\w.-]+#[1-9]\d*\b")  # owner/repo#N, an issue in another repo
TESTED = re.compile(r"^\s*[-*]\s+(C[1-9]\d*):\s+(tested through\s+\S.*?)\s*$")
PICK = re.compile(r"^\s*(Pick:\s+\S.*?)\s*$")
NONE = re.compile(r"\bnone\b", re.I)
GONE = ("Decisions", "Criteria", "Where each criterion is tested")


def words(text):
    return " ".join(text.split())


def section(text, title):
    """The lines under the "## title" heading, up to the next "##" or "###" heading, or None."""
    lines, inside = [], False
    for line in text.split("\n"):
        heading = HEADING.match(line)
        if heading:
            if inside:
                break
            inside = len(heading.group(1)) == 2 and heading.group(2).lower() == title.lower()
        elif inside:
            lines.append(line)
    return lines if inside or lines else None


def slices(text):
    """{slice name: its lines, from its "### T1: title" heading to the next heading}."""
    found, current = {}, None
    for line in text.split("\n"):
        match = SLICE_HEADING.match(line)
        if match:
            current = found.setdefault(match.group(1), [])
            current.append(line)
        elif HEADING.match(line) or re.match(r"^#\s", line):
            current = None
        elif current is not None:
            current.append(line)
    return {name: "\n".join(lines).strip() for name, lines in found.items()}


def read_slice(name, text):
    """(decisions {id: text}, criteria {id: text}, faults) of one slice."""
    decisions, wanted, tested, faults = {}, {}, {}, []
    bare, current = [], None  # decisions with no criterion yet; where a criterion goes
    for line in text.split("\n")[1:]:
        decision, nothing = DECISION.match(line), NO_DECISION.match(line)
        if decision:
            decisions[decision.group(1)] = words(decision.group(2))
            current = decision.group(1)
            bare.append(current)
        elif nothing:
            current = "none"
        elif CRITERION.match(line):
            match = CRITERION.match(line)
            if current is None:
                faults.append('%s: %s sits under no decision; put it under a decision or "No decision"' % (name, match.group(1)))
            if match.group(1) in wanted:
                faults.append("%s: %s is given twice" % (name, match.group(1)))
            wanted[match.group(1)] = words(match.group(2))
            if current in bare:
                bare.remove(current)
        elif TESTED.match(line):
            match = TESTED.match(line)
            tested[match.group(1)] = words(match.group(2))
    faults += ["%s: %s has no criterion" % (name, d) for d in bare]
    faults += ['%s: %s has no "tested through" line; write "- %s: tested through <what>"' % (name, c, c)
               for c in sorted(set(wanted) - set(tested), key=lambda c: int(c[1:]))]
    faults += ["%s: a \"tested through\" line for %s, which this slice does not give" % (name, c)
               for c in sorted(set(tested) - set(wanted), key=lambda c: int(c[1:]))]
    if not wanted:
        faults.append("%s: the slice has no criterion" % name)
    return decisions, wanted, faults


def pick_lines(text):
    """The "Pick: <link>" lines of a file, spacing evened."""
    return {words(m.group(1)) for m in map(PICK.match, text.split("\n")) if m}


def blueprint_faults(blueprint):
    """(criteria ids of the blueprint, faults) from its slices."""
    faults = []
    if not " ".join(section(blueprint, "What and why") or []).strip():
        faults.append('blueprint: no "## What and why" section')
    for title in GONE:
        if section(blueprint, title) is not None:
            faults.append('blueprint: the "## %s" section is gone; write each slice as "### T1: title" with its '
                          'decisions, criteria and "tested through" lines under it (the slice form)' % title)
    parts = slices(blueprint)
    if not parts:
        faults.append("blueprint: no slices; write each as \"### T1: title\" (the slice form)")
    seen, owner = {}, {}
    for name in sorted(parts, key=lambda n: int(n[1:])):
        decisions, criteria, bad = read_slice(name, parts[name])
        faults += bad
        for did, text in decisions.items():
            if did in seen and seen[did][1] != text:
                faults.append("%s is in %s and %s in different words" % (did, seen[did][0], name))
            seen.setdefault(did, (name, text))
        for cid in criteria:
            owner.setdefault(cid, []).append(name)
    for cid in sorted(owner, key=lambda c: int(c[1:])):
        if len(owner[cid]) > 1:
            faults.append("%s sits in more than one slice: %s" % (cid, ", ".join(owner[cid])))
    numbers = sorted(int(c[1:]) for c in owner)
    for n in range(1, numbers[-1] + 1) if numbers else []:
        if n not in numbers:
            faults.append("blueprint: the criteria skip C%d" % n)
    return owner, faults


def blockers(text, where):
    """(names of the tickets this one waits on, faults) from its "## Blocked by" section."""
    lines = section(text, "Blocked by")
    body = " ".join(lines or []).strip()
    if not body:
        return set(), ['%s: no "## Blocked by" section; write the tickets it waits on, or "none"' % where]
    elsewhere = OTHER_REPO.findall(body)
    named = set(TICKET_REF.findall(OTHER_REPO.sub(" ", body)))
    if (named or elsewhere) and NONE.search(body):
        return named, ['%s: "Blocked by" says both "none" and %s' % (where, ", ".join(sorted(named) + elsewhere))]
    if not named and not elsewhere and not NONE.search(body):
        return named, ['%s: "Blocked by" names no ticket and does not say "none"' % where]
    return named, []


def ring(waits):
    """The tickets of one ring of waiting, in order, or None when there is no ring."""
    done = set()
    for start in sorted(waits):
        path = []
        def walk(name):
            if name in path:
                return path[path.index(name):] + [name]
            if name in done or name not in waits:
                return None
            path.append(name)
            for nxt in sorted(waits[name]):
                found = walk(nxt)
                if found:
                    return found
            path.pop()
            done.add(name)
            return None
        found = walk(start)
        if found:
            return found
    return None


def check(blueprint, tickets):
    """Faults in the drafts, as lines of text. blueprint is its text; tickets is {name: text}."""
    owner, faults = blueprint_faults(blueprint)
    parts = slices(blueprint)
    picks = set()
    for text in parts.values():
        picks |= pick_lines(text)
    carried = set()
    covered, waits = set(), {}
    for name in sorted(tickets, key=lambda n: (len(n), n)):
        text = tickets[name]
        if not TICKET_NAME.match(name):
            faults.append("%s: name each ticket draft T1.md, T2.md and so on" % name)
        if not " ".join(section(text, "What to build") or []).strip():
            faults.append('%s: no "## What to build" section' % name)
        own = slices(text).get(name)
        if name not in parts:
            faults.append("%s: the blueprint has no slice of that name" % name)
        elif own is None:
            faults.append("%s: no slice; carry slice %s whole, between \"What to build\" and \"Blocked by\"" % (name, name))
        elif words(own) != words(parts[name]):
            faults.append("%s: its slice is not the blueprint's; copy it unchanged" % name)
        else:
            covered |= {cid for cid, names in owner.items() if name in names}
        carried |= pick_lines(text)
        waits[name], bad = blockers(text, name)
        faults += bad
        for other in sorted(waits[name] - set(tickets)):
            faults.append("%s: blocked by %s, which is not among the drafts" % (name, other))
    for pick in sorted(picks - carried):
        faults.append("no ticket carries the blueprint's Pick line: %s" % pick)
    for cid in sorted(set(owner) - covered, key=lambda c: int(c[1:])):
        faults.append("%s is in no ticket" % cid)
    found = ring(waits)
    if found:
        faults.append("the tickets wait on each other in a ring: " + " -> ".join(found))
    return faults


def main(argv):
    if len(argv) < 3:
        print(__doc__.strip().split("\n\n")[1].strip(), file=sys.stderr)
        return 2
    try:
        blueprint = Path(argv[1]).read_text(encoding="utf-8")
        tickets = {Path(p).stem: Path(p).read_text(encoding="utf-8") for p in argv[2:]}
    except (OSError, UnicodeDecodeError) as err:
        print("cannot read a draft: %s" % err, file=sys.stderr)
        return 2
    if len(tickets) != len(argv) - 2:
        print("two ticket drafts share a name; give each its own T number", file=sys.stderr)
        return 2
    faults = check(blueprint, tickets)
    for fault in faults:
        print(fault)
    if faults:
        return 1
    print("ok: %d criteria in %d tickets" % (len(blueprint_faults(blueprint)[0]), len(tickets)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
