#!/usr/bin/env python3
"""The stop step of Wright's queue workflow. A plain script: no agent, no model call.

  python3 -I wright_stop.py

Runs after the agent's step, whatever its result: a run that ends green can still leave a
ticket building. A build that finished properly leaves none, and then this does nothing.
Reads the owner from OWNER and the repository from REPO, and the tickets through `gh api`.
Each open ticket that still carries wright-building loses it, gains wright-bench and gets
a comment that the run ended before it was finished, naming the owner so that GitHub
notifies him. Closed tickets and tickets not yet started are left as they are.
"""

import json
import os
import subprocess
import sys

BUILDING = "wright-building"
BENCH = "wright-bench"


def stopped(issues, owner):
    """The moves for the tickets a run left building: number, label off, label on, comment."""
    comment = ("@%s: the run ended before this ticket was finished, so it is on the bench. "
               "Take `%s` off it to start the next run." % (owner, BENCH))
    return [{"number": i["number"], "remove": BUILDING, "add": BENCH, "comment": comment}
            for i in issues
            if "pull_request" not in i and i["state"] == "open"
            and {BUILDING, "wright-ticket"} <= {l["name"] for l in i.get("labels", [])}]


def gh(*args):
    return subprocess.run(["gh", "api", *args], check=True, capture_output=True, text=True).stdout


def main():
    repo, owner = os.environ["REPO"], os.environ["OWNER"]
    pages = json.loads(gh("--paginate", "--slurp", "repos/%s/issues?state=open&labels=%s&per_page=100"
                          % (repo, BUILDING)))
    for move in stopped([i for page in pages for i in page], owner):
        base = "repos/%s/issues/%d" % (repo, move["number"])
        gh("-X", "POST", base + "/labels", "-f", "labels[]=" + move["add"])
        gh("-X", "DELETE", base + "/labels/" + move["remove"])
        gh("-X", "POST", base + "/comments", "-f", "body=" + move["comment"])
        print("benched #%d" % move["number"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
