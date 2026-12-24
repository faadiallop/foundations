#!/usr/bin/env python3
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mason_gate as G  # noqa: E402
import mason_record as R  # noqa: E402

BUILDING = "mason-building"
BENCH = "mason-bench"


def stopped(issues, owner):
    comment = ("@%s: the run ended before this ticket was finished, so it is on the bench. "
               "Take `%s` off it to start the next run." % (owner, BENCH))
    return [{"number": i["number"], "remove": BUILDING, "add": BENCH, "comment": comment}
            for i in issues
            if "pull_request" not in i and i["state"] == "open"
            and {BUILDING, "mason-ticket"} <= {l["name"] for l in i.get("labels", [])}]


def fill(repo, blueprint):
    if blueprint is None:
        return
    seen = R.look(repo, blueprint)
    record = R.of_run(R.read(seen["comments"]), os.environ["GITHUB_RUN_ID"])
    if record is None:
        return
    result = R.last_result(os.path.join(os.environ["RUNNER_TEMP"], "claude-execution-output.json"))
    how = R.how_ended(os.environ.get("LEAD"), R.minutes_since(record["began"]), int(os.environ["LEAD_MINUTES"]), result)
    R.rewrite(repo, R.measure(repo, blueprint, R.ended(record, how, result), seen))


def main():
    repo, owner = os.environ["REPO"], os.environ["OWNER"]
    pages = json.loads(G.gh("--paginate", "--slurp", "repos/%s/issues?state=open&labels=%s&per_page=100"
                          % (repo, BUILDING)))
    for move in stopped([i for page in pages for i in page], owner):
        base = "repos/%s/issues/%d" % (repo, move["number"])
        G.gh("-X", "POST", base + "/labels", "-f", "labels[]=" + move["add"])
        G.gh("-X", "DELETE", base + "/labels/" + move["remove"])
        G.gh("-X", "POST", base + "/comments", "-f", "body=" + move["comment"])
        print("benched #%d" % move["number"])
    fill(repo, R.number_of(os.environ.get("BLUEPRINT")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
