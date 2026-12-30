#!/usr/bin/env python3
"""List the open-source projects that lately appeared for what the owner's work needs.

Usage: python3 -I new_projects.py --list open-source-watch.md
       python3 -I new_projects.py --for "speech recognition browser" [--for "..."] [--list open-source-watch.md]
With the list alone, it looks for each need under its heading "What to look for" and prints what was born in the last four
months. With --for, it looks for those words instead, and prints the older projects that are still kept up as well. What the
list names already is left out. It searches GitHub, and Hugging Face for words that begin with "hf:". It reads only, and
takes up to five minutes. One marked SAME NAME AS is most likely a copy, and may carry harm: leave it. One with many stars
that nobody has forked is not asked for: on Dec 22, 2026 alone some 390 such fakes were put up, each with about 500 stars.
"""
import argparse
import json
import re
import subprocess
import sys
import time
import urllib.request
from datetime import date, timedelta
from pathlib import Path

LATELY, KEPT_UP = timedelta(days=120), timedelta(days=90)
NOTICED, KNOWN, REAL = 50, 200, "forks:>=1"
EACH = 6
PAUSE = 2.1  # GitHub allows thirty searches a minute
TIMES_KNOWN = 5
NEED = re.compile(r"^\s*[-*]\s+(.+?):\s*(`.*)$")
MODELS = "https://huggingface.co/api/models?pipeline_tag=%s&sort=trendingScore&limit=40"


def github(query):
    out = subprocess.run(["gh", "api", "-X", "GET", "search/repositories", "-f", "q=" + query, "-f", "sort=stars",
                          "-f", "per_page=%d" % EACH], capture_output=True, text=True, check=True, timeout=120).stdout
    return json.loads(out)["items"]


def hugging_face(kind):
    with urllib.request.urlopen(MODELS % kind, timeout=60) as answer:
        return json.load(answer)


def needs_of(text):
    """Each need under "What to look for", with its search words."""
    inside, found = False, []
    for line in text.splitlines():
        if line.startswith("#"):
            inside = line.strip("# ").lower() == "what to look for"
        elif inside and NEED.match(line):
            need, rest = NEED.match(line).groups()
            found.append((need, re.findall(r"`([^`]+)`", rest)))
    return found


def namesake(p, ask_github):
    """A project of the same name under another owner that is far better known, or None."""
    name = p["full_name"].split("/")[1]
    found = ask_github("%s in:name stars:>=%d" % (name, TIMES_KNOWN * p["stargazers_count"]))
    return next((k for k in found if k["full_name"].split("/")[1].lower() == name.lower() and k["full_name"] != p["full_name"]),
                None)


def project_line(p, ask_github):
    licence = {None: "NO LICENCE", "NOASSERTION": "licence unclear"}
    spdx, known = (p["license"] or {}).get("spdx_id"), namesake(p, ask_github)
    copy = "SAME NAME AS %s (%d stars), " % (known["full_name"], known["stargazers_count"]) if known else ""
    return "%s, %s%d stars, %s, born %s, changed %s: %s" % (
        p["full_name"], copy, p["stargazers_count"], licence.get(spdx, spdx), p["created_at"][:10], p["pushed_at"][:10],
        " ".join((p["description"] or "no description").split())[:220])


def model_line(m):
    licence = next((t.split(":", 1)[1] for t in m["tags"] if t.startswith("license:")), "NO LICENCE")
    return "hf:%s, %d likes, %s, born %s" % (m["id"], m["likes"], licence, m["createdAt"][:10])


def look(words, own_words, since, kept, ask_github, ask_models):
    """What there is for these words, as names with what makes their line: the new, and for a plan's own words the older ones
    still kept up too."""
    if words.startswith("hf:"):
        born = [m for m in ask_models(words[3:]) if m["createdAt"][:10] >= since]
        return [("hf:" + m["id"], lambda m=m: model_line(m)) for m in born[:EACH]]
    found = ask_github("%s created:>=%s stars:>=%d %s" % (words, since, NOTICED, REAL))
    if own_words:
        found = found + ask_github("%s created:<%s pushed:>=%s stars:>=%d %s" % (words, since, kept, KNOWN, REAL))
    return [(p["full_name"], lambda p=p: project_line(p, ask_github)) for p in found]


def report(needs, weighed, own_words, since, kept, ask_github, ask_models):
    out, seen, before, silent = [], set(), [], None
    for need, searches in needs:
        lines = []
        for words in searches:
            try:
                found = look(words, own_words, since, kept, ask_github, ask_models)
            except (OSError, ValueError) as err:
                if not words.startswith("hf:"):
                    raise
                found, silent = [], err
            for name, line in found:
                if name.lower() in weighed:
                    before.append(name)
                elif name.lower() not in seen:
                    lines.append("- " + line())
                seen.add(name.lower())
        if lines:
            out += [need + ":", *lines, ""]
    if own_words and before:
        out += ["Weighed before, see the list: " + ", ".join(dict.fromkeys(before)), ""]
    if silent:
        out += ["Hugging Face could not be read (%s), so no model is listed." % silent, ""]
    return "\n".join(out).rstrip() or "Nothing new."


def main(argv, ask_github=github, ask_models=hugging_face, today=None, pause=PAUSE):
    parser = argparse.ArgumentParser(prog="new_projects.py")
    parser.add_argument("--list")
    parser.add_argument("--for", dest="words", action="append", default=[])
    try:
        opts = parser.parse_args(argv)
    except SystemExit as stop:
        return stop.code or 2
    text = Path(opts.list).read_text(encoding="utf-8") if opts.list else ""
    needs = [(words, [words]) for words in opts.words] or needs_of(text)
    if not needs:
        print('new_projects: give --for "words", or --list with a file that says its needs under "What to look for"',
              file=sys.stderr)
        return 2

    def paced(query):
        time.sleep(pause)
        return ask_github(query)

    def patient(kind):
        time.sleep(pause)
        try:
            return ask_models(kind)
        except OSError:
            time.sleep(5 * pause)
            return ask_models(kind)
    today = today or date.today()
    try:
        weighed = text.lower().replace("huggingface.co/", "hf:")
        print(report(needs, weighed, bool(opts.words), str(today - LATELY), str(today - KEPT_UP), paced, patient))
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as err:
        said = " ".join((getattr(err, "stderr", None) or str(err)).split())
        print("GitHub could not be searched (%s), so nothing is said of what is new." % said, file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
