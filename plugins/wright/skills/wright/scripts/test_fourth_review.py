"""Tests for the 'After the fourth review (#85)' paragraph of ticket #72.
Run: python3 -B -m unittest discover -s <this folder>
F1 and F2 are the paragraph's two items."""

import re
import unittest
from pathlib import Path

WRIGHT = Path(__file__).resolve().parent.parent
SKILL = (WRIGHT / "SKILL.md").read_text(encoding="utf-8")

FIRST = ("The first time in a conversation that you would wait for his answer, end your reply "
         "with one line telling him to switch to voice mode. If the reply has nothing else to give him, "
         "such as an answer he asked for, that line is the whole reply.")
ONCE = "Give it once per conversation, never again, and never try to detect the mode he is in."


class FourthReview(unittest.TestCase):
    def test_F1_notice_rule_opens_with_the_exact_two_sentences_and_keeps_once_sentence(self):
        sec = SKILL.split("## Asking for the owner's word")[1].split("## The bench")[0]
        m = re.search(r"\*\*The voice-mode notice\.\*\*(.*?)(?=\n- \*\*|\Z)", sec, re.S)
        self.assertTrue(m)
        self.assertTrue(m.group(1).strip().startswith(FIRST), m.group(1))
        self.assertIn(ONCE, m.group(1))

    def test_F2_step_3_does_not_restate_the_notice_and_points_to_asking_section(self):
        body = SKILL.split("## Find the step")[1].split("## Tickets")[0]
        s = re.search(r"^3\. (.*)$", body, re.M).group(1).lower()
        self.assertNotIn("notice", s)
        self.assertNotIn("voice", s)
        self.assertRegex(s, r"gives? the answer; the fix's blueprint waits for his reply only where the asking section")


if __name__ == "__main__":
    unittest.main()
