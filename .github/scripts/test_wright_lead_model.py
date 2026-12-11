"""Tests for wright_lead_model.py. Run: python3 -I -B -m unittest discover -s .github/scripts -p test_wright_lead_model.py"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wright_lead_model as M  # noqa: E402

WITH_LINE = "Builder model: `sonnet`\nReviewer model: `sonnet`\nLead model: opus\n\nNeither is tried again.\n"
WITHOUT_LINE = "Builder model: `sonnet`\nReviewer model: `sonnet`\n\nNeither is tried again.\n"


class LeadModel(unittest.TestCase):
    """The workflow takes the lead's model from the "Lead model:" line of Wright's build step."""

    def test_lead_model_is_read_from_its_line(self):
        self.assertEqual(M.lead_model(WITH_LINE), "opus")

    def test_lead_model_is_sonnet_when_the_line_is_absent(self):
        self.assertEqual(M.lead_model(WITHOUT_LINE), "sonnet")

    def test_lead_model_ignores_backticks_around_the_name(self):
        self.assertEqual(M.lead_model("Lead model: `sonnet`\n"), "sonnet")

    def test_lead_model_is_sonnet_when_the_name_is_not_a_model_name(self):
        self.assertEqual(M.lead_model("Lead model: opus --dangerously\n"), "sonnet")

    def test_lead_model_is_sonnet_when_the_file_is_missing(self):
        self.assertEqual(M.read("/no/such/build.md"), "sonnet")

    def test_lead_model_is_read_from_a_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "build.md")
            Path(path).write_text(WITH_LINE, encoding="utf-8")
            self.assertEqual(M.read(path), "opus")


if __name__ == "__main__":
    unittest.main()
