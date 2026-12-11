#!/usr/bin/env python3
import re
import sys
from pathlib import Path

USAGE = "python3 -I check_tickets.py BLUEPRINT.md T1.md [T2.md ...]"
HEADING = re.compile(r"^##\s+(.+?)\s*$")
CRITERION = re.compile(r"^\s*[-*]\s+\*\*(C[1-9]\d*)\.\*\*\s+(\S.*?)\s*$")
TICKET_NAME = re.compile(r"^T[1-9]\d*$")
TICKET_REF = re.compile(r"\bT[1-9]\d*\b")
OTHER_REPO = re.compile(r"(?<![\w./-])[\w.-]+/[\w.-]+#[1-9]\d*\b")
TESTED = re.compile(r"^\s*[-*]\s+(C[1-9]\d*):\s+(tested through\s+\S.*?)\s*$")
PICK = re.compile(r"^\s*(Pick:\s+\S.*?)\s*$")
NONE = re.compile(r"\bnone\b", re.I)
UNREADABLE_LINE_CHARS = 60


def section(text, title):
    lines, inside = [], False
    for line in text.split("\n"):
        heading = HEADING.match(line)
        if heading:
            if inside:
                break
            inside = heading.group(1).lower() == title.lower()
        elif inside:
            lines.append(line)
    return lines if inside or lines else None


def criteria(text, where):
    lines = section(text, "Criteria")
    if lines is None:
        return {}, ['%s: no "## Criteria" section' % where]
    found, faults = {}, []
    for line in lines:
        if not line.strip():
            continue
        match = CRITERION.match(line)
        if not match:
            faults.append('%s: write each criterion on one line as "- **C1.** text"; cannot read: %s'
                          % (where, line.strip()[:UNREADABLE_LINE_CHARS]))
            continue
        name, wording = match.group(1), " ".join(match.group(2).split())
        if name in found:
            faults.append("%s: %s is given twice" % (where, name))
        found[name] = wording
    if not found and not faults:
        faults.append("%s: no criteria" % where)
    return found, faults


def tested_lines(text, title):
    found = {}
    for line in section(text, title) or []:
        match = TESTED.match(line)
        if match:
            found[match.group(1)] = "%s: %s" % (match.group(1), " ".join(match.group(2).split()))
    return found


def pick_lines(text):
    return {" ".join(m.group(1).split()) for m in map(PICK.match, text.split("\n")) if m}


def blueprint_faults(wanted):
    numbers = sorted(int(name[1:]) for name in wanted)
    missing = [n for n in range(1, numbers[-1] + 1) if n not in numbers] if numbers else []
    return ["blueprint: the criteria skip C%d" % n for n in missing]


def blockers(text, where):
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
    wanted, faults = criteria(blueprint, "blueprint")
    faults += blueprint_faults(wanted)
    tested = tested_lines(blueprint, "Where each criterion is tested")
    for cid in sorted(wanted, key=lambda c: int(c[1:])):
        if cid not in tested:
            faults.append('blueprint: %s has no "tested through" line; write "- %s: tested through <what>"' % (cid, cid))
    picks = pick_lines("\n".join(section(blueprint, "Decisions") or []))
    carried = set()
    covered, waits = set(), {}
    for name in sorted(tickets, key=lambda n: (len(n), n)):
        text = tickets[name]
        if not TICKET_NAME.match(name):
            faults.append("%s: name each ticket draft T1.md, T2.md and so on" % name)
        if not " ".join(section(text, "What to build") or []).strip():
            faults.append('%s: no "## What to build" section' % name)
        cited, bad = criteria(text, name)
        faults += bad
        for cid, wording in sorted(cited.items(), key=lambda item: int(item[0][1:])):
            if cid not in wanted:
                faults.append("%s: %s is not a criterion of the blueprint" % (name, cid))
            elif wording != wanted[cid]:
                faults.append("%s: %s is not in the blueprint's words; copy it unchanged" % (name, cid))
            else:
                covered.add(cid)
        have = tested_lines(text, "Tested through")
        for cid in sorted(cited, key=lambda c: int(c[1:])):
            if cid not in tested:
                continue
            if cid not in have:
                faults.append('%s: %s lacks its "tested through" line' % (name, cid))
            elif have[cid] != tested[cid]:
                faults.append('%s: %s\'s "tested through" line is not in the blueprint\'s words; copy it unchanged' % (name, cid))
        carried |= pick_lines(text)
        waits[name], bad = blockers(text, name)
        faults += bad
        for other in sorted(waits[name] - set(tickets)):
            faults.append("%s: blocked by %s, which is not among the drafts" % (name, other))
    for pick in sorted(picks - carried):
        faults.append("no ticket carries the blueprint's Pick line: %s" % pick)
    for cid in sorted(set(wanted) - covered, key=lambda c: int(c[1:])):
        faults.append("%s is in no ticket" % cid)
    found = ring(waits)
    if found:
        faults.append("the tickets wait on each other in a ring: " + " -> ".join(found))
    return faults


def main(argv):
    if len(argv) < 3:
        print(USAGE, file=sys.stderr)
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
    wanted, _ = criteria(blueprint, "blueprint")
    print("ok: %d criteria in %d tickets" % (len(wanted), len(tickets)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
