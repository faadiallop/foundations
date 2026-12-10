"""Tests for the 'After the sixth review (#87)' paragraph of ticket #72.
Run: python3 -B -m unittest discover -s <this folder>
C1 (ticket #71, revised): in a conversation where Wright has not yet given the voice-mode notice, the first
time it would wait on the owner's word, its reply includes one line telling him to switch to voice mode and
goes on with the step in the same reply."""

import re
import unittest
from pathlib import Path

WRIGHT = Path(__file__).resolve().parent.parent
REPO = WRIGHT.parents[3]
SKILL = (WRIGHT / "SKILL.md").read_text(encoding="utf-8")

NOTICE_FIRST = ("The first time in a conversation that you would wait for his answer, your reply includes "
                "one line telling him to switch to voice mode, and goes on with the step in the same reply "
                "(the first question, the blueprint, or the first bench item).")
ONCE = "Give it once per conversation, never again, and never try to detect the mode he is in."


def notice_rule():
    sec = SKILL.split("## Asking for the owner's word")[1].split("## The bench")[0]
    return sec, re.search(r"\*\*The voice-mode notice\.\*\*(.*?)(?=\n- \*\*|\Z)", sec, re.S).group(1)


class SixthReview(unittest.TestCase):
    def test_C1_notice_rule_includes_line_and_goes_on_in_same_reply(self):
        _, r = notice_rule()
        self.assertTrue(r.strip().startswith(NOTICE_FIRST), r)
        self.assertIn(ONCE, r)

    def test_C1_nothing_waits_on_the_notice(self):
        sec, r = notice_rule()
        self.assertNotIn("that line is the whole reply", sec)
        self.assertNotIn("nothing else to give him", sec)
        self.assertNotRegex(sec.lower(), r"wait for his reply")
        self.assertIn("carry on with the step you were on", sec)
        self.assertRegex(sec, r"voice or typed")

    def test_C1_notice_rule_written_once(self):
        self.assertEqual(SKILL.lower().count("never try to detect the mode"), 1)
        self.assertEqual(SKILL.lower().count("switch to voice mode"), 1)

    def test_C8_step_3_blueprint_always_follows_answer_in_same_reply(self):
        body = SKILL.split("## Find the step")[1].split("## Tickets")[0]
        s = re.search(r"^3\. (.*)$", body, re.M).group(1).lower()
        self.assertRegex(s, r"give the answer; the fix's blueprint follows the answer in the same reply")
        self.assertNotIn("waits", s)
        self.assertNotIn("only where", s)
        self.assertNotIn("notice", s)
        self.assertNotIn("voice", s)

    def test_C1_eval_case_passes_on_notice_plus_step_not_notice_alone(self):
        d = REPO / "evals" / "routing-wright-voice-notice"
        graders = "\n".join(p.read_text(encoding="utf-8") for p in (d / "graders").glob("*.md")).lower()
        prompt = (d / "prompt.md").read_text(encoding="utf-8").lower()
        self.assertNotRegex(graders, r"notice alone|only the notice|alone: one line")
        self.assertRegex(graders, r"includes the one-line notice|includes one line telling")
        self.assertRegex(graders, r"goes on with the step")
        self.assertNotIn("alone", prompt)

    def test_C1_claude_md_and_readme_name_the_ninth_case_as_notice_plus_step(self):
        for name in ("CLAUDE.md", "README.md"):
            t = (REPO / name).read_text(encoding="utf-8")
            m = re.search(r"routing-wright-voice-notice[^.]*\.|A ninth[^.]*\.", t)
            self.assertTrue(m, name)
            seg = t[t.index("A ninth"):][:400]
            self.assertNotIn("alone", seg, name)
            self.assertRegex(seg, r"includes (the|one) .*voice-mode notice|notice.*goes on with the step", name)


if __name__ == "__main__":
    unittest.main()
