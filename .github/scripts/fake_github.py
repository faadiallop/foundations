import datetime
import itertools
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import mason_gate as G
import mason_record as R

REPO = "faadiallop/foundations"
BEGAN = datetime.datetime(2026, 12, 24, 10, 0, tzinfo=datetime.timezone.utc)
WORKFLOW = {"login": "github-actions[bot]", "type": "Bot"}
LEAD = {"login": "claude[bot]", "type": "Bot"}
OWNER = {"login": "faadiallop", "type": "User"}


class GitHub:

    def __init__(self, repo):
        self.repo = repo
        self.issues, self.comments, self.pulls, self.refs, self.elsewhere = {}, {}, [], {}, {}
        self.starts, self.writes, self.refuse_starts, self.refuse = [], [], False, None
        self.ids = itertools.count(1)

    def issue(self, number, labels=(), body="", state="open", closed_at=None, reason=None):
        self.issues[number] = {"number": number, "state": state, "body": body, "closed_at": closed_at,
                               "state_reason": reason, "labels": [{"name": n} for n in labels]}

    def blueprint(self, number, labels=(), state="open"):
        self.issue(number, ["mason-blueprint", *labels], state=state)

    def ticket(self, number, blueprint=10, labels=(), blockers="none", **more):
        ref = "#%d" % blueprint if isinstance(blueprint, int) else blueprint
        self.issue(number, ["mason-ticket", *labels],
                   "Blueprint: %s\n\n## What to build\nx\n\n## Blocked by\n\n%s\n" % (ref, blockers), **more)

    def pull(self, branch, draft=False, state="open"):
        self.pulls.append({"number": 90 + len(self.pulls), "state": state, "draft": draft, "head": {"ref": branch}})

    def comment(self, number, body, user=LEAD, at="2026-12-24T10:10:00Z"):
        self.comments.setdefault(number, []).append(
            {"id": next(self.ids), "user": user, "body": body, "created_at": at})

    def labels(self, number):
        return {l["name"] for l in self.issues[number]["labels"]}

    def bodies(self, number):
        return [c["body"] for c in self.comments.get(number, [])]

    def __call__(self, *args, token=None):
        args = [a for a in args if a not in ("--paginate", "--slurp")]
        method = args[args.index("-X") + 1] if "-X" in args else "GET"
        fields = dict(a.split("=", 1) for a in args if re.match(r"[\w\[\]]+=", a))
        path = next(a for a in args if a.startswith("repos/"))
        if method != "GET":
            self.writes.append((method, path))
        if self.refuse and self.refuse(method, path):
            raise subprocess.CalledProcessError(1, "gh", stderr="refused")
        if path.endswith("/dispatches"):
            self.starts.append((path.split("/actions/")[0][len("repos/"):], fields.get("inputs[closed]")))
            if self.refuse_starts:
                raise subprocess.CalledProcessError(1, "gh", stderr="refused")
            return ""
        here = "repos/%s" % self.repo
        if path == here or not path.startswith(here + "/"):
            found = self.elsewhere.get(path[len("repos/"):].replace("/issues/", "#"), {"default_branch": "main"})
            if found is None:
                raise subprocess.CalledProcessError(1, "gh")
            return json.dumps(found)
        return json.dumps(self.answer(method, path[len(here) + 1:], fields))

    def answer(self, method, path, fields):
        path, _, query = path.partition("?")
        if path.endswith("/"):
            raise subprocess.CalledProcessError(1, "gh", stderr="gh: Request path could not be canonicalized. (HTTP 400)")
        if path == "issues":
            wanted = dict(q.split("=") for q in query.split("&"))
            return [[i for i in self.issues.values() if wanted["state"] in ("all", i["state"])
                     and ("labels" not in wanted or wanted["labels"] in self.labels(i["number"]))]]
        if path == "pulls":
            return [self.pulls]
        if path.startswith("git/matching-refs/heads/"):
            prefix = path[len("git/matching-refs/heads/"):]
            return [[{"ref": "refs/heads/" + b, "object": {"sha": s}} for b, s in self.refs.items()
                     if b.startswith(prefix)]]
        if path.startswith("compare/"):
            return {"ahead_by": 0 if path.split("...")[1] in ("base", "main") else 1}
        found = re.fullmatch(r"issues/comments/(\d+)", path)
        if found:
            home, one = next((n, c) for n, cs in self.comments.items() for c in cs if c["id"] == int(found.group(1)))
            if method == "DELETE":
                self.comments[home].remove(one)
            else:
                one["body"] = fields["body"]
            return one
        found = re.fullmatch(r"issues/(\d+)/comments", path)
        if found:
            number = int(found.group(1))
            if method == "GET":
                return [self.comments.get(number, [])]
            self.comment(number, fields["body"], WORKFLOW)
            return self.comments[number][-1]
        found = re.fullmatch(r"issues/(\d+)/labels(?:/([\w-]+))?", path)
        issue = self.issues[int(found.group(1))]
        if method == "DELETE":
            if found.group(2) not in self.labels(issue["number"]):
                raise subprocess.CalledProcessError(1, "gh", stderr="gh: Label does not exist (HTTP 404)")
            issue["labels"] = [l for l in issue["labels"] if l["name"] != found.group(2)]
        else:
            issue["labels"].append({"name": fields["labels[]"]})
        return []


class Build(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.temp = Path(folder.name)
        self.github = GitHub(REPO)
        self.github.blueprint(10)
        self.github.ticket(11)

    def run_script(self, script, minutes=0, event="workflow_dispatch", payload=None, **env):
        (self.temp / "event.json").write_text(json.dumps(payload or {}))
        env = {"REPO": REPO, "OWNER": OWNER["login"], "BLUEPRINT": "#10", "GITHUB_RUN_ID": "501", "LEAD_MINUTES": "120",
               "RUNNER_TEMP": str(self.temp), "GITHUB_WORKSPACE": str(self.temp / "work"),
               "GITHUB_EVENT_NAME": event, "GITHUB_EVENT_PATH": str(self.temp / "event.json"),
               "GH_TOKEN": "workflow-token", "MASON_SIGNIN_FILE": "", **env}
        at = BEGAN + datetime.timedelta(minutes=minutes)
        with mock.patch.dict(os.environ, env), mock.patch.object(G, "gh", self.github), \
                mock.patch.object(R, "now", lambda: at):
            return script.main()

    def keep(self, messages):
        (self.temp / "claude-execution-output.json").write_text(json.dumps(messages))

    def record(self):
        found = R.read(self.github.comments.get(10, []))
        self.assertEqual(len(found), 1)
        return found[0]
