"""Tests for the 'After the fifth review (#86)' paragraph of ticket #72.
Run: python3 -B -m unittest discover -s <this folder>
C8: a task that ends in an answer and points to a fix gives the answer, then the fix's blueprint."""

import re
import unittest
from pathlib import Path

WRIGHT = Path(__file__).resolve().parent.parent
SKILL = (WRIGHT / "SKILL.md").read_text(encoding="utf-8")


def step3():
    body = SKILL.split("## Find the step")[1].split("## Tickets")[0]
    return re.search(r"^3\. (.*)$", body, re.M).group(1).lower()


class FifthReview(unittest.TestCase):
    def test_C8_step_3_names_both_cases_and_points_to_asking_section(self):
        s = step3()
        self.assertIn("give the answer", s)
        self.assertRegex(s, r"blueprint waits for his reply only where the asking section")
        self.assertRegex(s, r"otherwise (it )?follows the answer in the same reply")

    def test_C8_step_3_still_does_not_restate_the_notice_rule(self):
        s = step3()
        self.assertNotIn("notice", s)
        self.assertNotIn("voice", s)


if __name__ == "__main__":
    unittest.main()
