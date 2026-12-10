"""Tests for the 'After the third review (#84)' paragraph of ticket #72.
Run: python3 -B -m unittest discover -s <this folder>
T1 and T2 are the paragraph's two trims: plain pointers to the asking section."""

import unittest
from pathlib import Path

WRIGHT = Path(__file__).resolve().parent.parent
README = (WRIGHT.parents[1] / "README.md").read_text(encoding="utf-8")
SKILL = (WRIGHT / "SKILL.md").read_text(encoding="utf-8")


class ThirdReview(unittest.TestCase):
    def test_T1_readme_voice_line_does_not_paraphrase_when_notice_comes(self):
        lines = [l for l in README.split("## The line of work")[1].split("## Where things")[0].splitlines()
                 if "voice mode" in l.lower()]
        self.assertEqual(len(lines), 1)
        s = lines[0].lower()
        self.assertNotIn("first waits", s)
        self.assertNotIn("before it", s)
        self.assertIn("asking", s)
        self.assertIn("skill.md", s)

    def test_T2_bench_does_not_paraphrase_recommended_first(self):
        bench = SKILL.split("## The bench")[1].lower()
        self.assertNotIn("you recommend goes first", bench)
        self.assertIn("section above", bench)


if __name__ == "__main__":
    unittest.main()
