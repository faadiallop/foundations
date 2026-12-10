"""Tests for the 'After review (#76, #77)' paragraph of ticket #72.
Run: python3 -B -m unittest discover -s <this folder>

The rules are prose an agent follows, so the tests read the skill files and the
README; the paragraph's words are the expected values. R1 to R4 are its four items."""

import re
import unittest
from pathlib import Path

WRIGHT = Path(__file__).resolve().parent.parent
README = (WRIGHT.parents[1] / "README.md").read_text(encoding="utf-8")
SKILL = (WRIGHT / "SKILL.md").read_text(encoding="utf-8")
DESIGN = (WRIGHT / "references" / "design.md").read_text(encoding="utf-8")


def step(n):
    m = re.search(rf"^{n}\. (.*)$", SKILL.split("## Find the step")[1].split("## Tickets")[0], re.M)
    return m.group(1).lower() if m else ""


def line_of_work():
    return README.split("## The line of work")[1].split("## Where things are")[0].lower()


class AfterReview(unittest.TestCase):
    def test_R1_readme_file_table_names_shared_asking_rules(self):
        row = [l for l in README.splitlines() if l.startswith("| `skills/wright/SKILL.md`")][0].lower()
        self.assertIn("shared rules for asking the owner's word", row)

    def test_R1_readme_line_of_work_has_voice_mockups_bench(self):
        s = line_of_work()
        self.assertIn("voice mode", s)
        self.assertRegex(s, r"three mock-ups.*after the decisions|after the decisions.*three mock-ups")
        self.assertRegex(s, r"bench.*one item at a time|one item at a time.*bench")

    def test_R2_order_design_then_mockups_then_blueprint(self):
        s = line_of_work()
        i, j, k = s.index("**design.**"), s.index("**mock-ups.**"), s.index("**blueprint.**")
        self.assertTrue(i < j < k)
        self.assertRegex(s[j:k], r"where (the work|there) has? a screen|no screen|left out")

    def test_R2_design_close_hands_on_by_screen(self):
        close = DESIGN.split("**Close.**")[1].lower()
        self.assertRegex(close, r"has a screen.*mock-ups")
        self.assertRegex(close, r"otherwise.*blueprint|no screen.*blueprint")

    def test_R3_change_with_a_screen_always_needs_decisions(self):
        self.assertIn("a change with a screen always needs his decisions", SKILL.lower())

    def test_R4_fix_needing_decisions_goes_through_design_first(self):
        s = step(3)
        self.assertRegex(s, r"needs his decisions.*design questions.*mock-ups.*blueprint")


if __name__ == "__main__":
    unittest.main()
