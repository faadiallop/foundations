"""Tests for ticket #72: one path for working things out, a blueprint for every change.
Run: python3 -B -m unittest discover -s <this folder>

The rules are prose an agent follows, so the tests read the skill files and the
README; the criterion's words are the expected values."""

import re
import unittest
from pathlib import Path

WRIGHT = Path(__file__).resolve().parent.parent
README = (WRIGHT.parents[1] / "README.md").read_text(encoding="utf-8")
SKILL = (WRIGHT / "SKILL.md").read_text(encoding="utf-8")
DESIGN = (WRIGHT / "references" / "design.md").read_text(encoding="utf-8")
BLUEPRINT = (WRIGHT / "references" / "blueprint.md").read_text(encoding="utf-8")
BUILD = (WRIGHT / "references" / "build.md").read_text(encoding="utf-8")


def step(n):
    m = re.search(rf"^{n}\. (.*)$", SKILL.split("## Find the step")[1].split("## Tickets")[0], re.M)
    return m.group(1) if m else ""


class OnePath(unittest.TestCase):
    def test_C7_no_decisions_change_gets_blueprint_with_decisions_none(self):
        s = step(5).lower()
        self.assertIn("blueprint", s)
        self.assertIn("blueprint.md", s)
        self.assertRegex(s, r'decisions section says "none"')
        self.assertRegex(s, r"no questions|skip the questions|asks? no question")
        self.assertRegex(BLUEPRINT, r'Decisions.*"none"')
        for text in (SKILL, BUILD, BLUEPRINT):
            self.assertNotRegex(text.lower(), r"one ticket in full|ticket shown for his one word|change that has no blueprint")

    def test_C7_blueprint_shown_in_full(self):
        self.assertRegex(BLUEPRINT, r"(?i)show him the whole blueprint")

    def test_C8_answer_then_fix_blueprint_in_full(self):
        s = step(3).lower()
        self.assertRegex(s, r"give the answer; the fix's blueprint follows the answer in the same reply")
        self.assertRegex(s, r"blueprint shown in full, never a summary")

    def test_C9_working_things_out_one_path(self):
        s = step(4).lower()
        for w in ("plan", "decision", "idea", "change", "let's design", "let's figure out"):
            self.assertIn(w, s)
        self.assertIn("design.md", s)
        self.assertRegex(DESIGN.lower(), r"listing the settled decisions|list of the settled decisions|settled decisions as one numbered list")
        self.assertRegex(DESIGN.lower(), r"whether everything is settled")

    def test_C10_after_yes_blueprint_without_asking_or_end_filing_nothing(self):
        close = DESIGN.split("**Close.**")[1].lower()
        self.assertRegex(close, r"blueprint.md")
        self.assertIn("without asking first", close)
        self.assertRegex(close, r"call for no change|calls? for none|no change")
        self.assertIn("filing nothing", close)

    def test_C13_rule_for_needing_decisions(self):
        self.assertIn("could be built more than one way and he would notice and care which", SKILL)
        self.assertNotIn("two sound builders", SKILL)

    def test_C14_readme(self):
        low = README.lower()
        self.assertIn("one question at a time", low)
        self.assertNotIn("in rounds", low)
        self.assertNotIn("one ticket, shown to him", low)
        self.assertNotIn("one word", low)
        row = [l for l in README.splitlines() if "grilling" in l][0]
        self.assertNotIn("rounds of numbered questions", row)
        self.assertNotRegex(row.lower(), r"each with a recommended answer; facts")
        self.assertIn("blueprint", low.split("## where things are")[0])


if __name__ == "__main__":
    unittest.main()
