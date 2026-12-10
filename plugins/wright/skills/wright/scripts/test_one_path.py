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


def line_of_work():
    return README.split("## The line of work")[1].split("## Where things are")[0].lower()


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
        for gone in ("waits", "only where"):
            self.assertNotIn(gone, s)

    def test_C8_fix_needing_decisions_goes_through_design_first(self):
        self.assertRegex(step(3).lower(), r"needs his decisions.*design questions.*mock-ups.*blueprint")

    def test_C9_working_things_out_one_path(self):
        s = step(4).lower()
        for w in ("plan", "decision", "idea", "change", "let's design", "let's figure out"):
            self.assertIn(w, s)
        self.assertIn("design.md", s)
        self.assertRegex(DESIGN.lower(), r"listing the settled decisions|list of the settled decisions|settled decisions as one numbered list")
        self.assertRegex(DESIGN.lower(), r"whether everything is settled")

    def test_C9_line_4_names_both_ways_in(self):
        s = step(4).lower()
        self.assertIn("a change that needs his decisions", s)
        self.assertRegex(s, r"work out|let's design|let's figure out")

    def test_C10_after_yes_blueprint_without_asking_or_end_filing_nothing(self):
        close = DESIGN.split("**Close.**")[1].lower()
        self.assertRegex(close, r"blueprint.md")
        self.assertIn("without asking first", close)
        self.assertRegex(close, r"call for no change|calls? for none|no change")
        self.assertIn("filing nothing", close)

    def test_C10_design_close_hands_on_by_screen(self):
        close = DESIGN.split("**Close.**")[1].lower()
        self.assertRegex(close, r"has a screen.*mock-ups")
        self.assertRegex(close, r"otherwise.*blueprint|no screen.*blueprint")

    def test_C13_rule_for_needing_decisions(self):
        self.assertIn("could be built more than one way and he would notice and care which", SKILL)
        self.assertNotIn("two sound builders", SKILL)
        self.assertIn("a change with a screen always needs his decisions", SKILL.lower())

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

    def test_C14_readme_file_table_names_shared_asking_rules(self):
        row = [l for l in README.splitlines() if l.startswith("| `skills/wright/SKILL.md`")][0].lower()
        self.assertIn("shared rules for asking the owner's word", row)

    def test_C14_readme_line_of_work_has_voice_mockups_bench(self):
        s = line_of_work()
        self.assertIn("voice mode", s)
        self.assertRegex(s, r"three mock-ups.*after the decisions|after the decisions.*three mock-ups")
        self.assertRegex(s, r"bench.*one item at a time|one item at a time.*bench")

    def test_C14_readme_order_design_then_mockups_then_blueprint(self):
        s = line_of_work()
        i, j, k = s.index("**design.**"), s.index("**mock-ups.**"), s.index("**blueprint.**")
        self.assertTrue(i < j < k)
        self.assertRegex(s[j:k], r"where (the work|there) has? a screen|no screen|left out")


if __name__ == "__main__":
    unittest.main()
