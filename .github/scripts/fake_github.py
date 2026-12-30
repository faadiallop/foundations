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

GH = G.gh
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
        self.hands, self.no_graphql = {}, False
        self.ids = itertools.count(1)

    def issue(self, number, labels=(), body="", state="open", closed_at=None, reason=None):
        self.issues[number] = {"number": number, "state": state, "body": body, "closed_at": closed_at,
                               "state_reason": reason, "labels": [{"name": n} for n in labels]}

    def blueprint(self, number, labels=(), state="open", cap="$60", cost="$0"):
        lines = ["New cost: %s\n" % cost if cost else "", "Building cap: %s\n" % cap if cap else "No number.\n"]
        self.issue(number, ["mason-blueprint", *labels], "".join(lines), state)

    def ticket(self, number, blueprint=10, labels=(), blockers="none", **more):
        ref = "#%d" % blueprint if isinstance(blueprint, int) else blueprint
        self.issue(number, ["mason-ticket", *labels],
                   "Blueprint: %s\n\n## What to build\nx\n\n## Blocked by\n\n%s\n" % (ref, blockers), **more)

    def pull(self, branch, draft=False, state="open", merged_at=None):
        self.pulls.append({"number": 90 + len(self.pulls), "state": state, "draft": draft, "merged_at": merged_at,
                           "head": {"ref": branch}})

    def comment(self, number, body, user=LEAD, at="2026-12-24T10:10:00Z"):
        one, home = next(self.ids), "https://github.com/%s/issues/%d" % (self.repo, number)
        self.comments.setdefault(number, []).append(
            {"id": one, "user": user, "body": body, "created_at": at, "updated_at": at, "issue_url": home,
             "html_url": "%s#issuecomment-%d" % (home, one)})

    def labels(self, number):
        return {l["name"] for l in self.issues[number]["labels"]}

    def bodies(self, number):
        return [c["body"] for c in self.comments.get(number, [])]

    def edited(self, number, editor, author="faadiallop"):
        self.hands[number] = {"author": author and {"login": author}, "lastEditedAt": "2026-12-24T09:00:00Z",
                              "editor": editor and {"login": editor}}

    def graphql(self, args):
        fields = dict(a.split("=", 1) for a in args if re.match(r"\w+=", a))
        repo, number = "%s/%s" % (fields["owner"], fields["name"]), int(fields["number"])
        found = self.issues.get(number) if repo == self.repo else self.elsewhere.get("%s#%d" % (repo, number))
        if self.no_graphql or found is None:
            raise subprocess.CalledProcessError(1, "gh", stderr="gh: Could not resolve to an Issue")
        untouched = {"author": {"login": "faadiallop"}, "lastEditedAt": None, "editor": None}
        source = {"body": found.get("body", ""), **untouched, **self.hands.get(number, {})}
        return json.dumps({"data": {"repository": {"issue": source}}})

    def __call__(self, *args, token=None):
        if args[0] == "graphql":
            return self.graphql(args)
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
                one.update(body=fields["body"], updated_at=R.now().strftime(R.STAMP))
            return one
        if path == "issues/comments":
            since = dict(q.split("=") for q in query.split("&"))["since"]
            return [[c for cs in self.comments.values() for c in cs if c["updated_at"] >= since]]
        found = re.fullmatch(r"issues/(\d+)/comments", path)
        if found:
            number = int(found.group(1))
            if method == "GET":
                return [self.comments.get(number, [])]
            self.comment(number, fields["body"], WORKFLOW, R.now().strftime(R.STAMP))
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


class Shaky(GitHub):
    """GitHub behind the real `gh` helper, where the one call numbered `at` goes wrong once: it fails before GitHub does
    anything, or, where `lost`, GitHub does it and the answer never comes."""

    def __init__(self, repo):
        super().__init__(repo)
        self.at, self.lost, self.asked = None, False, []

    def __call__(self, *args, token=None):
        with mock.patch.object(subprocess, "run", self.program), mock.patch("time.sleep"):
            return GH(*args, **({"token": token} if token else {}))

    def program(self, command, **_):
        fails = len(self.asked) == self.at
        self.asked.append(command[2:])
        if fails and not self.lost:
            raise subprocess.CalledProcessError(1, "gh", stderr="gh: Bad Gateway (HTTP 502)")
        out = super().__call__(*command[2:])
        if fails:
            raise subprocess.CalledProcessError(1, "gh", stderr='Post "https://api.github.com/x": EOF')
        return subprocess.CompletedProcess(command, 0, out, "")


class Build(unittest.TestCase):

    GITHUB = GitHub

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.temp = Path(folder.name)
        self.github = self.GITHUB(REPO)
        self.github.blueprint(10)
        self.github.ticket(11)

    def run_script(self, script, minutes=0, event="workflow_dispatch", payload=None, **env):
        (self.temp / "event.json").write_text(json.dumps(payload or {}))
        (self.temp / "output").write_text("")
        env = {"REPO": REPO, "OWNER": OWNER["login"], "BLUEPRINT": "#10", "GITHUB_RUN_ID": "501", "LEAD_MINUTES": "120",
               "RUNNER_TEMP": str(self.temp), "GITHUB_WORKSPACE": str(self.temp / "work"),
               "GITHUB_OUTPUT": str(self.temp / "output"), "GITHUB_EVENT_NAME": event, "GITHUB_EVENT_PATH": str(self.temp / "event.json"),
               "GH_TOKEN": "workflow-token", "MASON_SIGNIN_FILE": "", **env}
        at = BEGAN + datetime.timedelta(minutes=minutes)
        with mock.patch.dict(os.environ, env), mock.patch.object(G, "gh", self.github), \
                mock.patch.object(R, "now", lambda: at):
            return script.main()

    def outputs(self):
        return dict(line.split("=", 1) for line in (self.temp / "output").read_text().splitlines())

    def keep(self, messages):
        (self.temp / "claude-execution-output.json").write_text(json.dumps(messages))

    def record(self):
        found = R.read(self.github.comments.get(10, []))
        self.assertEqual(len(found), 1)
        return found[0]
