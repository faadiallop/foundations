#!/usr/bin/env python3
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mason_cap as C  # noqa: E402
import mason_gate as G  # noqa: E402
import mason_record as R  # noqa: E402


def settled(repo, blueprint, records, seen):
    """The records, with any lead whose end nothing judged filled in: one build runs at a time, so it is over."""
    out = []
    for record in records:
        if not record["how"]:
            record = R.ended(record, "machine lost", longest=int(os.environ["LEAD_MINUTES"]))
            record = R.measure(repo, blueprint, record, seen)
            R.rewrite(repo, record)
        out.append(record)
    return out


def begin(repo, blueprint, run, cap):
    """Begin the lead's record, and give what this lead may use: 0 where the cap is reached and none starts."""
    seen = R.look(repo, blueprint)
    limit = C.limit(cap, R.used(settled(repo, blueprint, R.read(seen["comments"]), seen))[0])
    record = R.open_new(repo, blueprint, run, seen, cap, limit)
    if not limit:
        R.rewrite(repo, R.measure(repo, blueprint, R.ended(record, "building cap"), seen))
    return limit


def main():
    repo, ref = os.environ["REPO"], os.environ["BLUEPRINT"]
    blueprint = R.number_of(ref)
    found = C.source(G.gh, *G.home_of(blueprint or ref, repo))
    refusal = C.refusal(found, os.environ["OWNER"]) or C.cost_refusal(found)
    if refusal:
        print("begin: no lead starts on %s, since %s" % (ref, refusal[0]))
        return 1
    cap = C.number(found)
    limit = C.limit(cap, 0) if blueprint is None else begin(repo, blueprint, os.environ["GITHUB_RUN_ID"], cap)
    if limit:
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            out.write("limit=%.2f\n" % limit)
    print("begin: the lead may use $%.2f of the building cap of $%.2f" % (limit, cap) if limit
          else "begin: no lead starts, since less than $%d of the building cap of $%.2f is left" % (C.LEAST, cap))
    return 0


if __name__ == "__main__":
    sys.exit(main())
