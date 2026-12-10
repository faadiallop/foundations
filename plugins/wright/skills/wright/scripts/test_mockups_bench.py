"""Tests for ticket #73: mock-ups after the decisions, the whole-blueprint approval,
the bench one item at a time. Run: python3 -B -m unittest discover -s <this folder>

The rules are prose an agent follows, so the tests read the skill files; the
criterion's words are the expected values."""

import re
import unittest
from pathlib import Path

WRIGHT = Path(__file__).resolve().parent.parent
SKILL = (WRIGHT / "SKILL.md").read_text(encoding="utf-8")
DESIGN = (WRIGHT / "references" / "design.md").read_text(encoding="utf-8")
BLUEPRINT = (WRIGHT / "references" / "blueprint.md").read_text(encoding="utf-8")
ASKING = "Asking for the owner's word"


def part(text, heading):
    m = re.search(re.escape(heading) + r".*?\n(.*?)(?=\n## |\Z)", text, re.S)
    return m.group(1).lower() if m else ""


class MockupsAndBench(unittest.TestCase):
    def test_C6_exactly_three_mockups_after_decisions_blueprint_names_pick(self):
        s = part(BLUEPRINT, "## Show the competing versions")
        self.assertIn("exactly three competing versions", s)
        self.assertIn("mock-ups where the work has a screen", s)
        self.assertRegex(s, r"after (he|the owner) confirms the decisions")
        self.assertRegex(BLUEPRINT.lower(), r"decisions.*names the version he picks")
        low = DESIGN.lower()
        self.assertNotIn("two or three mock-ups", low)
        self.assertNotIn("before the questions", low)

    def test_C15_changes_show_only_named_mockups_until_a_pick(self):
        s = part(BLUEPRINT, "## Show the competing versions")
        self.assertIn("only the versions he named", s)
        self.assertIn("changed as he asked", s)
        self.assertIn("whether he wants that version", s)
        self.assertRegex(s, r"three new (versions|mock-ups|ones)")
        self.assertRegex(s, r"every request|until he picks a version")
        self.assertRegex(s, r"only then.*blueprint|blueprint.*only (after|then)")
        self.assertIn(ASKING.lower(), s)
        for restated in ("recommended one first", "two or three choices", "worded so"):
            self.assertNotIn(restated, s)

    def test_C12_blueprint_whole_in_one_message_with_verdict(self):
        s = part(BLUEPRINT, "## Get his approval")
        self.assertIn("whole blueprint", s)
        self.assertIn("one message", s)
        self.assertIn("whether you would approve it", s)

    def test_C11_bench_one_item_a_message_grouped_by_repo_in_shared_form(self):
        b = SKILL.split("## The bench")[1].lower()
        self.assertRegex(b, r"one item (to|in) a message|one item at a time")
        self.assertRegex(b, r"grouped by repo|group(ed)? .*by repo|repo by repo")
        self.assertIn("form of a question", b)
        self.assertIn("section above", b)
        self.assertNotIn("an item to a line or two", b)
        self.assertNotIn("worded so", b)
        self.assertEqual(SKILL.lower().count("recommended one first"), 1)


if __name__ == "__main__":
    unittest.main()
