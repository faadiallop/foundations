#!/usr/bin/env python3
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paid_run  # noqa: E402

USAGE = "python3 -I check_tickets.py BLUEPRINT.md T1.md [T2.md ...]"
HEADING = re.compile(r"^(#{2,3})\s+(.+?)\s*$")
SLICE_HEADING = re.compile(r"^###\s+(T[1-9]\d*):\s*\S")
DECISION = re.compile(r"^\s*[-*]\s+\*\*(D[1-9]\d*)\.\*\*\s+(\S.*?)\s*$")
NO_DECISION = re.compile(r"^\s*[-*]\s+\*\*No decision\.\*\*\s*$", re.I)
CRITERION = re.compile(r"^\s*[-*]\s+\*\*(C[1-9]\d*)\.\*\*\s+(\S.*?)\s*$")
TICKET_NAME = re.compile(r"^T[1-9]\d*$")
TICKET_REF = re.compile(r"\bT[1-9]\d*\b")
OTHER_REPO = re.compile(r"(?<![\w./-])[\w.-]+/[\w.-]+#[1-9]\d*\b")
TESTED = re.compile(r"^\s*[-*]\s+(C[1-9]\d*):\s+(tested through\s+\S.*?)\s*$")
PICK = re.compile(r"^\s*(Pick:\s+\S.*?)\s*$")
PICK_LINK = re.compile(r"^Pick:\s+https?://\S+/(?:tree|blob)/mason/prototypes-[1-9]\d*(?:/\S*)?$")
NONE = re.compile(r"\bnone\b", re.I)
CAP = re.compile(r"^[^\w\n]*Building cap:(?:[^\w\n]*\$(\d+(?:\.\d{1,2})?)| *(none, built in Duet))[^\w\n]*$", re.M)
SPENDING = re.compile(r"^[^\w\n]*Spending cap:(?:[^\w\n]*\$(\d+(?:\.\d{1,2})?)[^\w\n]*$)?", re.M)
PROOF = re.compile(r"^[^\w\n]*(Cheapest proof:.*?)[`* \t\r]*$", re.M)
MOST_FOR_TESTS, MOST_A_WEEK = 8, 90
NEW_COST = re.compile(r"^[^\w\n]*New cost:[^\w$\n]*([$\w].*?)[\t\r .*_`]*$", re.M)
ACCEPTED = re.compile(r"[$\w].*, accepted by the owner on [A-Z][a-z]+ \d{1,2}, \d{4}")
RELEASE = re.compile(r"^(?:[^\w\n]|_)*Release[*_]*:.*$", re.M | re.I)
RELEASE_NOW = re.compile(r"Release: now\. [^\w\n]*\w.*")
IDEA = re.compile(r"^Idea:[^\S\n]*(.*?)[^\S\n]*$", re.M)
IDEAS = re.compile(r"none|(?:[\w.-]+/[\w.-]+)?#[1-9]\d*(?:, (?:[\w.-]+/[\w.-]+)?#[1-9]\d*)*")
PART = re.compile(r"^\s*[-*]\s+(\S.*?)\s*$")
NO_PART = re.compile(r"none\.?", re.I)
PART_COST = re.compile(r"\bCost: (\$0|already paid)(?=\. [A-Z]|\.?$)")
PART_NEEDS = {"Licence:": re.compile(r"\bLicence: \w"), "Cost:": re.compile(r"\bCost: \S"),
              "Also looked at, <date>:": re.compile(r"\bAlso looked at, \w+ \d{1,2}, \d{4}: \w")}
GONE = ("Decisions", "Criteria", "Where each criterion is tested")


def words(text):
    return " ".join(text.split())


def section(text, title):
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
    decisions, wanted, tested, faults = {}, {}, {}, []
    without_criterion, current = [], None
    for line in text.split("\n")[1:]:
        decision, nothing = DECISION.match(line), NO_DECISION.match(line)
        if decision:
            decisions[decision.group(1)] = words(decision.group(2))
            current = decision.group(1)
            without_criterion.append(current)
        elif nothing:
            current = "none"
        elif CRITERION.match(line):
            match = CRITERION.match(line)
            if current is None:
                faults.append('%s: %s sits under no decision; put it under a decision or "No decision"' % (name, match.group(1)))
            if match.group(1) in wanted:
                faults.append("%s: %s is given twice" % (name, match.group(1)))
            wanted[match.group(1)] = words(match.group(2))
            if current in without_criterion:
                without_criterion.remove(current)
        elif TESTED.match(line):
            match = TESTED.match(line)
            tested[match.group(1)] = words(match.group(2))
    faults += ["%s: %s has no criterion" % (name, d) for d in without_criterion]
    faults += ['%s: %s has no "tested through" line; write "- %s: tested through <what>"' % (name, c, c)
               for c in sorted(set(wanted) - set(tested), key=lambda c: int(c[1:]))]
    faults += ["%s: a \"tested through\" line for %s, which this slice does not give" % (name, c)
               for c in sorted(set(tested) - set(wanted), key=lambda c: int(c[1:]))]
    if not wanted:
        faults.append("%s: the slice has no criterion" % name)
    return decisions, wanted, faults


def building_cap(text):
    """The most dollars the building may use, "none, built in Duet", or None where no line, or more than one, says it."""
    found = {match.groups() for match in CAP.finditer(text)}
    if len(found) != 1:
        return None
    dollars, duet = found.pop()
    return duet or float(dollars) or None


def new_cost(text):
    """What he would have to pay and does not pay today, in the words of the one line that says it, or None where no line,
    or more than one, does."""
    found = {words(m.group(1)) for m in NEW_COST.finditer(text)}
    return found.pop() if len(found) == 1 else None


def may_be_paid(cost):
    """Whether work with this new cost may start: it costs nothing new, or he accepted that very cost on a day it names."""
    return cost == "$0" or bool(cost and ACCEPTED.fullmatch(cost))


def cost_faults(blueprint):
    cost, faults = new_cost(blueprint), []
    if cost is None:
        faults.append('blueprint: no one line on what is new to pay for; write "New cost: $0"')
    elif not may_be_paid(cost):
        faults.append('blueprint: "New cost: %s" may not start; plan it with free parts and write "New cost: $0", or file '
                      'nothing and put the idea off with its cost' % cost)
    caps = [m.group(1) for m in SPENDING.finditer(blueprint)]
    if caps and (len(caps) > 1 or not caps[0] or float(caps[0]) > MOST_FOR_TESTS):
        faults.append('blueprint: the Spending cap is not one line, "Spending cap: $N", of $%d at most; keep to the paid checks '
                      "this change can reach, or split the work" % MOST_FOR_TESTS)
    proofs = PROOF.findall(blueprint)
    if caps and (len(proofs) != 1 or paid_run.fault(proofs[0])):
        faults.append("blueprint: a Spending cap starts a paid run, so write one line under it on the proof. %s"
                      % paid_run.fault(""))
    parts = [m.group(1) for m in map(PART.match, section(blueprint, "Outside parts") or []) if m]
    if not parts:
        faults.append('blueprint: no "## Outside parts" section that says what the work takes from outside the repo; give each '
                      'part a line, or write "- None."')
    for part in parts:
        if NO_PART.fullmatch(part):
            continue
        name = part.split(":")[0]
        faults += ['blueprint: the outside part "%s" does not say "%s"' % (name, need)
                   for need, there in PART_NEEDS.items() if not there.search(part)]
        if cost == "$0" and PART_NEEDS["Cost:"].search(part) and not PART_COST.search(part):
            faults.append('blueprint: the outside part "%s" costs something, and "New cost: $0" says that nothing does' % name)
    return faults


def release_faults(blueprint):
    lines = [line.rstrip() for line in RELEASE.findall(blueprint)]
    if lines and (len(lines) > 1 or not RELEASE_NOW.fullmatch(lines[0])):
        return ['blueprint: what begins "Release:" is not one line, "Release: now. <why>"; write that one line with '
                'its reason, or none where the change can wait']
    return []


def pick_lines(text):
    return {words(m.group(1)) for m in map(PICK.match, text.split("\n")) if m}


def blueprint_faults(blueprint):
    named = IDEA.findall(blueprint)
    faults = [] if len(named) == 1 and IDEAS.fullmatch(named[0]) else [
        'blueprint: no one line that names the idea it builds; write "Idea: #N", with owner/repo before the "#" for one in '
        'another repo, or "Idea: none"']
    if not " ".join(section(blueprint, "What and why") or []).strip():
        faults.append('blueprint: no "## What and why" section')
    for title in GONE:
        if section(blueprint, title) is not None:
            faults.append('blueprint: the "## %s" section is gone; write each slice as "### T1: title" with its '
                          'decisions, criteria and "tested through" lines under it (the slice form)' % title)
    cap = building_cap(blueprint)
    if cap is None:
        faults.append('blueprint: no one building cap; write one line, "Building cap: $N" with the most its building may '
                      'use, or "Building cap: none, built in Duet"')
    elif isinstance(cap, float) and cap > MOST_A_WEEK:
        faults.append("blueprint: the building cap is over $%d, the most that builds in one repo may use in a week; split the "
                      "work" % MOST_A_WEEK)
    faults += cost_faults(blueprint)
    faults += release_faults(blueprint)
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
    for pick in sorted(p for p in picks if not PICK_LINK.match(p)):
        faults.append("the blueprint's Pick line is not a link into a mason/prototypes-<N> branch: %s" % pick)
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
    print("ok: %d criteria in %d tickets" % (len(blueprint_faults(blueprint)[0]), len(tickets)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
