"""Tests for C23 and C24 (ticket F5, blueprint #95). Run: python3 -B -m unittest discover -s <this folder>

The workflow and the repo's instructions are text, so the tests read them; the
criterion's words are the expected values."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[5]
WORKFLOW = (REPO / ".github/workflows/routing-evals.yml").read_text(encoding="utf-8")
CLAUDE = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
README = (REPO / "README.md").read_text(encoding="utf-8")


def on_block():
    m = re.search(r"^on:\n((?:[ \t]+.*\n|\n)*)", WORKFLOW, re.M)
    return m.group(1) if m else ""


def routing_text(text):
    """The lines of a document that speak of the routing evals."""
    return " ".join(l for l in text.splitlines() if "outing evals" in l or "routing-evals.yml" in l)


class RoutingEvalsTrigger(unittest.TestCase):
    def test_c23_no_start_on_push_to_main(self):
        on = on_block()
        self.assertTrue(on, "no on: block found")
        self.assertNotRegex(on, r"(?m)^ {2}push:", "C23: the workflow still starts on a push")

    def test_c23_still_starts_by_hand(self):
        self.assertRegex(on_block(), r"(?m)^ {2}workflow_dispatch:", "C23: the by-hand start is gone")

    def test_c23_no_comment_says_it_runs_after_a_merge(self):
        comments = " ".join(l for l in WORKFLOW.splitlines() if l.lstrip().startswith("#"))
        self.assertNotRegex(comments, r"(?i)after a merge|just after its merge|main after a merge")

    def test_c24_instructions_and_readme_name_reviewer_and_hand(self):
        for name, text in (("CLAUDE.md", CLAUDE), ("README.md", README)):
            t = routing_text(text)
            self.assertRegex(t, r"Wright's reviewer", "C24: %s lacks the reviewer" % name)
            self.assertRegex(t, r"before the pull request", "C24: %s lacks 'before the pull request'" % name)
            self.assertRegex(t, r"by hand on `main`", "C24: %s lacks 'by hand on `main`'" % name)

    def test_c24_no_longer_say_after_a_merge(self):
        for name, text in (("CLAUDE.md", CLAUDE), ("README.md", README)):
            self.assertNotRegex(routing_text(text), r"(?i)after (a|its) merge|just after", "C24: %s" % name)

    def test_c24_keeps_token_cases_and_command(self):
        self.assertIn("CLAUDE_CODE_OAUTH_TOKEN", CLAUDE)
        self.assertIn("claude plugin eval . --eval-dir evals --runs 1 --ablation none --max-cost-usd 3", CLAUDE)


if __name__ == "__main__":
    unittest.main()
