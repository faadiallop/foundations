#!/usr/bin/env python3
import base64
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mason_gate as G  # noqa: E402
import mason_record as R  # noqa: E402

BUILDING = "mason-building"
SECRETS = ("GH_TOKEN", "GITHUB_TOKEN", "MASON_START_TOKEN")


def building(issues):
    return [i["number"] for i in issues if "pull_request" not in i and i["state"] == "open"
            and {BUILDING, "mason-ticket"} <= G.names(i)]


def git(*args, **env):
    clean = {k: v for k, v in os.environ.items() if k not in SECRETS and not k.startswith("GIT_")}
    clean.update(env, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True, env=clean, timeout=300).stdout


def sign_ins():
    try:
        with open(os.environ.get("MASON_SIGNIN_FILE") or os.devnull) as f:
            newest = f.read().strip()
    except OSError:
        newest = ""
    return [t for t in (newest, os.environ["GH_TOKEN"]) if t]


def signed_in(server, token):
    key = "http.%s/.extraheader" % server
    word = base64.b64encode(("x-access-token:" + token).encode()).decode()
    return {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": key, "GIT_CONFIG_VALUE_0": "AUTHORIZATION: basic " + word}


def unpushed(work, branch):
    try:
        return git("-C", work, "rev-list", "-1", "refs/heads/" + branch, "--not", "--remotes") != ""
    except subprocess.CalledProcessError:
        return False


def push(work, repo, branch):
    """Push from a clone that shares the work's objects and none of its hooks or settings, which the lead could have changed."""
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com")
    ref = "refs/heads/%s" % branch
    with tempfile.TemporaryDirectory() as clone:
        git("clone", "--quiet", "--bare", "--shared", work, clone)
        for token in sign_ins():
            try:
                git("-C", clone, "push", "--quiet", "%s/%s.git" % (server, repo), "%s:%s" % (ref, ref),
                    **signed_in(server, token))
                return True
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
                why = " ".join(str(e.stderr or "it took too long").replace(token, "***").split())
                print("stop: a push of %s was refused: %s" % (branch, why))
    return False


def save(repo, tickets):
    work = os.environ.get("GITHUB_WORKSPACE", os.getcwd())
    waiting = [b for b in ("mason/t%d" % n for n in tickets) if unpushed(work, b)]
    return [b for b in waiting if not push(work, repo, b)]


def put_back(repo, tickets):
    failed = 0
    for n in tickets:
        try:
            G.gh("-X", "DELETE", "repos/%s/issues/%d/labels/%s" % (repo, n, BUILDING))
            print("stop: #%d is unstarted again" % n)
        except subprocess.CalledProcessError as e:
            if "HTTP 404" in (e.stderr or ""):
                continue
            failed += 1
            print("stop: GitHub refused to put #%d back" % n)
    return failed


def fill(repo, blueprint, unsaved):
    seen = R.look(repo, blueprint)
    record = R.of_run(R.read(seen["comments"]), os.environ["GITHUB_RUN_ID"])
    if record is None:
        return
    if R.cancelled_before_the_lead():
        R.withdraw(repo, record)
        return
    if record["how"]:
        return
    if os.environ.get("LEAD") == "skipped":
        record = {**record, "limit": 0}
    result = R.last_result(os.path.join(os.environ["RUNNER_TEMP"], "claude-execution-output.json"))
    how = R.how_ended(os.environ.get("LEAD"), os.environ.get("STATUS") == "cancelled", R.minutes_since(record["began"]),
                      int(os.environ["LEAD_MINUTES"]), result)
    R.rewrite(repo, R.measure(repo, blueprint, {**R.ended(record, how, result), "unsaved": unsaved}, seen))


def main():
    repo, blueprint = os.environ["REPO"], R.number_of(os.environ.get("BLUEPRINT"))
    tickets = building(G.pages("repos/%s/issues?state=open&labels=%s&per_page=100" % (repo, BUILDING)))
    unsaved = save(repo, tickets)
    failed = put_back(repo, tickets)
    if blueprint is not None:
        fill(repo, blueprint, unsaved)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
