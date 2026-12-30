import contextlib
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paid_run as P  # noqa: E402

GOOD = {
    "this": "Cheapest proof: this run, of the new coach answering a real member.",
    "passed": "Cheapest proof: the atheism practice round, which passed: https://github.com/o/r/actions/runs/5.",
    "not used": "Cheapest proof: a replay of the kept ending. Not used because the fault is in the first reply.",
}


class PaidRunLine(unittest.TestCase):
    def test_each_of_the_three_forms_passes(self):
        for form, line in GOOD.items():
            with self.subTest(form):
                self.assertEqual(P.fault(line), "")
                self.assertEqual(P.read(line)[0], form)

    def test_a_line_that_names_a_cheaper_check_and_gives_no_reason_is_refused(self):
        self.assertIn("Cheapest proof: <check>. Not used because <why>.", P.fault("Cheapest proof: a unit test."))

    def test_anything_short_of_a_full_line_is_refused(self):
        for bad in ("", "go", "Cheapest proof:", "Cheapest proof: this run.", "Cheapest proof: this run, of it",
                    "Cheapest proof: this run. Not used because it was easier to run",
                    "Cheapest proof: a replay. Not used because slow",
                    "Cheapest proof: a replay, which passed:", "The cheapest proof is this run, of the whole fix"):
            with self.subTest(bad):
                self.assertNotEqual(P.fault(bad), "")

    def test_a_form_copied_with_its_blanks_unfilled_is_refused(self):
        for form in P.FORMS:
            with self.subTest(form):
                self.assertNotEqual(P.fault(form), "")

    def test_the_command_says_what_is_wrong_and_exits_1(self):
        for line, status in (("nothing", 1), (GOOD["this"], 0)):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(P.main(["paid_run.py", line]), status)
            self.assertIn("Cheapest proof:", out.getvalue())


if __name__ == "__main__":
    unittest.main()
