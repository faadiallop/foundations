"""Tests for the 'After the second review (#78, #79, #80)' paragraph of ticket #72.
Run: python3 -B -m unittest discover -s <this folder>

The rules are prose an agent follows, so the tests read the skill file and the README.
S1 to S3 are the paragraph's three items."""

import re
import unittest
from pathlib import Path

WRIGHT = Path(__file__).resolve().parent.parent
README = (WRIGHT.parents[1] / "README.md").read_text(encoding="utf-8")
SKILL = (WRIGHT / "SKILL.md").read_text(encoding="utf-8")


def step(n):
    m = re.search(rf"^{n}\. (.*)$", SKILL.split("## Find the step")[1].split("## Tickets")[0], re.M)
    return m.group(1).lower() if m else ""


def notice_rule():
    sec = SKILL.split("## Asking for the owner's word")[1].split("## The bench")[0]
    m = re.search(r"\*\*The voice-mode notice\.\*\*(.*?)(?=\n- \*\*|\Z)", sec, re.S)
    return m.group(1).lower() if m else ""


class SecondReview(unittest.TestCase):
    def test_S1_line_4_names_both_ways_in(self):
        s = step(4)
        self.assertIn("a change that needs his decisions", s)
        self.assertRegex(s, r"work out|let's design|let's figure out")

    def test_S2_readme_voice_line_names_notice_and_points_to_section(self):
        lines = [l for l in README.split("## The line of work")[1].split("## Where things")[0].splitlines()
                 if "voice mode" in l.lower()]
        self.assertEqual(len(lines), 1)
        s = lines[0].lower()
        self.assertIn("asking", s)
        self.assertIn("skill.md", s)
        self.assertNotIn("once per conversation", s)
        self.assertNotIn("in a line of its own", s)

    def test_S3_answer_with_fix_first_reply_ends_with_notice_then_blueprint_after_reply(self):
        s = step(3)
        self.assertRegex(s, r"notice.*(not yet|has not|hasn't).*given|not yet given.*notice|(not yet|has not|hasn't) been given.*notice")
        self.assertRegex(s, r"ends with the (one-line )?(voice-mode )?notice")
        self.assertRegex(s, r"blueprint.*after his reply|after his reply.*blueprint")

    def test_S3_notice_rule_allows_answer_before_notice(self):
        r = notice_rule()
        self.assertRegex(r, r"answer.*ends with|ends with.*answer|answer.*then the notice")

    def test_S3_notice_rule_written_once(self):
        self.assertEqual(SKILL.lower().count("never try to detect the mode"), 1)


if __name__ == "__main__":
    unittest.main()
