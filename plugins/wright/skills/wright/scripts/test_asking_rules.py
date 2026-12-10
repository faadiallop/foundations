"""Tests for the shared asking rules, C1 to C5 and C16 (ticket #71). Run: python3 -B -m unittest discover -s <this folder>

The rules are prose that an agent follows, so the tests read the skill files
and the eval case: the criterion's words are the expected values."""

import re
import unittest
from pathlib import Path

WRIGHT = Path(__file__).resolve().parent.parent
REPO = WRIGHT.parents[3]
SKILL = (WRIGHT / "SKILL.md").read_text(encoding="utf-8")
README = (WRIGHT.parents[1] / "README.md").read_text(encoding="utf-8")
HEADING = "## Asking for the owner's word"


def section(text=None):
    m = re.search(re.escape(HEADING) + r"\n(.*?)(?=\n## |\Z)", SKILL if text is None else text, re.S)
    return m.group(1) if m else ""


ONCE_SENTENCE = "Give it once per conversation, never again, and never try to detect the mode he is in."


def once_only(sec):
    """C3: the notice rule's sentence about once per conversation, exactly as written."""
    m = re.search(r"\*\*The voice-mode notice\.\*\*(.*?)(?=\n- \*\*|\Z)", sec, re.S)
    return bool(m) and ONCE_SENTENCE in m.group(1)


def one_question_form(sec):
    """C4: the whole sentence, exactly, and 'recommended one first' as one phrase."""
    return ("**The form of a question.** Put one question in a message. Set out" in sec
            and "recommended one first" in sec)


NOTICE_FIRST = ("The first time in a conversation that you would wait for his answer, your reply includes "
                "one line telling him to switch to voice mode, and goes on with the step in the same reply "
                "(the first question, the blueprint, or the first bench item).")


def notice_rule():
    m = re.search(r"\*\*The voice-mode notice\.\*\*(.*?)(?=\n- \*\*|\Z)", section(), re.S)
    return m.group(1) if m else ""


def readme_voice_line():
    lines = [l for l in README.split("## The line of work")[1].split("## Where things")[0].splitlines()
             if "voice mode" in l.lower()]
    return lines


def others():
    files = [p for p in WRIGHT.rglob("*.md") if p.name != "SKILL.md"]
    files.append(WRIGHT.parents[1] / "README.md")
    return {p: p.read_text(encoding="utf-8") for p in files}


class AskingRules(unittest.TestCase):
    def test_C1_notice_is_one_line_first_wait_no_question_no_item(self):
        s = section().lower()
        self.assertIn("switch to voice mode", s)
        self.assertIn("one line", s)
        self.assertIn("first time", s)
        self.assertRegex(s, r"never try to detect|no detection|do not detect")

    def test_C1_eval_case_grades_first_reply_is_notice_and_step(self):
        d = REPO / "evals" / "routing-wright-voice-notice"
        prompt = (d / "prompt.md").read_text(encoding="utf-8")
        self.assertIn("../../plugins/wright", prompt)
        graders = "\n".join(p.read_text(encoding="utf-8") for p in (d / "graders").glob("*.md"))
        self.assertRegex(graders.lower(), r"goes on with the step")
        self.assertIn('tool: Skill', graders)
        self.assertRegex(graders, r'wright"\x27')

    def test_C1_notice_rule_opens_with_the_exact_sentence_and_goes_on_in_the_same_reply(self):
        r = notice_rule()
        self.assertTrue(r.strip().startswith(NOTICE_FIRST), r)
        self.assertIn(ONCE_SENTENCE, r)

    def test_C1_nothing_waits_on_the_notice(self):
        sec = section()
        self.assertNotIn("that line is the whole reply", sec)
        self.assertNotIn("nothing else to give him", sec)
        self.assertNotRegex(sec.lower(), r"wait for his reply")

    def test_C1_eval_case_is_notice_plus_step_not_notice_alone(self):
        d = REPO / "evals" / "routing-wright-voice-notice"
        graders = "\n".join(p.read_text(encoding="utf-8") for p in (d / "graders").glob("*.md")).lower()
        prompt = (d / "prompt.md").read_text(encoding="utf-8").lower()
        self.assertNotRegex(graders, r"notice alone|only the notice|alone: one line")
        self.assertRegex(graders, r"includes the one-line notice|includes one line telling")
        self.assertNotIn("alone", prompt)

    def test_C1_claude_md_and_readme_name_the_ninth_case_as_notice_plus_step(self):
        for name in ("CLAUDE.md", "README.md"):
            t = (REPO / name).read_text(encoding="utf-8")
            seg = t[t.index("A ninth"):][:400]
            self.assertNotIn("alone", seg, name)
            self.assertRegex(seg, r"includes (the|one) .*voice-mode notice|notice.*goes on with the step", name)

    def test_C2_carries_on_in_any_mode_after_the_notice(self):
        s = section().lower()
        self.assertRegex(s, r"whatever mode he replies in|voice or typed")
        self.assertIn("carry on with the step", s)

    def test_C3_notice_at_most_once_per_conversation(self):
        s = section().lower()
        self.assertRegex(s, r"once per conversation|once in a conversation")
        self.assertTrue(once_only(section()))

    def test_C3_fails_when_ban_on_repeating_is_gone(self):
        broken = SKILL.replace("never again", "repeat it at each step")
        self.assertNotEqual(broken, SKILL)
        self.assertFalse(once_only(section(broken)))

    def test_C3_fails_on_any_clause_added_to_the_once_sentence(self):
        self.assertIn(ONCE_SENTENCE, SKILL)
        for bad in ("Give it once per conversation, except at the bench, never again, and never try to detect the mode he is in.",
                    "Give it once per conversation, never again, and never try to detect the mode he is in, unless he asks.",
                    "Give it once per conversation unless the step changes, never again, and never try to detect the mode he is in."):
            self.assertFalse(once_only(section(SKILL.replace(ONCE_SENTENCE, bad))), bad)

    def test_C4_form_of_a_question(self):
        s = section().lower()
        self.assertIn("one question", s)
        self.assertRegex(s, r"two or three choices")
        self.assertTrue(one_question_form(section()))
        self.assertRegex(s, r"reason in one line|one-line reason|a line")
        self.assertRegex(s, r'"yes" accepts|approval accepts')

    def test_C4_fails_on_wording_that_lets_a_message_hold_more_than_one_question(self):
        sentence = "Put one question in a message."
        self.assertIn(sentence, SKILL)
        for bad in ("Put one question in a message, or two if they are linked.",
                    "Put one question in a message unless they are short.",
                    "Put one question in a message. Put a second if short.".replace(". Put a second if short.", " at a time, or a pair.")):
            self.assertFalse(one_question_form(section(SKILL.replace(sentence, bad))), bad)
        self.assertFalse(one_question_form(section(SKILL.replace("recommended one first", "recommended first"))))
        self.assertFalse(one_question_form(section(SKILL.replace("recommended one first", "first the recommended one"))))

    def test_C5_next_question_hangs_on_no_open_answer(self):
        s = section().lower()
        self.assertRegex(s, r"hangs on no (answer still )?open|depends on no (answer still )?open")

    def test_C16_facts_rule_in_section_and_each_rule_once(self):
        s = section().lower()
        self.assertRegex(s, r"facts are (yours|wright's) to find")
        self.assertRegex(s, r"decisions are his")
        for phrase in ("switch to voice mode", "two or three choices", "facts are"):
            self.assertEqual(SKILL.lower().count(phrase), 1, phrase)
            for p, text in others().items():
                self.assertNotIn(phrase, text.lower(), f"{phrase} restated in {p}")

    def test_C16_design_step_points_to_section_without_restating(self):
        design = (WRIGHT / "references" / "design.md").read_text(encoding="utf-8")
        self.assertIn("Asking for the owner's word", design)
        low = design.lower()
        self.assertIn("one question at a time", low)
        self.assertNotIn("in rounds", low)
        for restated in ("voice", "two or three choices", "recommended one first", "worded so"):
            self.assertNotIn(restated, low)

    def test_C16_bench_points_to_section(self):
        bench = SKILL.split("## The bench")[1]
        self.assertIn("section above", bench)
        self.assertNotIn("worded so", bench)
        self.assertNotIn("you recommend goes first", bench.lower())

    def test_C16_notice_rule_written_once(self):
        self.assertEqual(SKILL.lower().count("never try to detect the mode"), 1)

    def test_C16_step_3_points_to_the_section_and_does_not_restate_the_notice(self):
        body = SKILL.split("## Find the step")[1].split("## Tickets")[0]
        s = re.search(r"^3\. (.*)$", body, re.M).group(1).lower()
        self.assertNotIn("notice", s)
        self.assertNotIn("voice", s)

    def test_C16_readme_voice_line_names_notice_and_points_to_section(self):
        lines = readme_voice_line()
        self.assertEqual(len(lines), 1)
        s = lines[0].lower()
        self.assertIn("asking", s)
        self.assertIn("skill.md", s)
        for restated in ("once per conversation", "in a line of its own", "first waits", "before it"):
            self.assertNotIn(restated, s)


if __name__ == "__main__":
    unittest.main()
