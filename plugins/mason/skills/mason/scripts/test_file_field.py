import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_tickets  # noqa: E402
import file_field as F  # noqa: E402

FIELD = "Beekeeping"
SEATS = ["Seat One", "Seat Two", "Seat Three"]


def run(argv, issues=None):
    out, err = io.StringIO(), io.StringIO()
    with tempfile.TemporaryDirectory() as tmp:
        if issues is not None:
            path = Path(tmp) / "issues.json"
            path.write_text(json.dumps(issues), encoding="utf-8")
            argv = argv + ["--issues", str(path)]
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = F.main(argv)
    return status, out.getvalue(), err.getvalue()


def args(*extra):
    seats = [a for s in SEATS for a in ("--seat", s)]
    return ["--field", FIELD, *seats, "--dry-run", *extra]


class FilingStep(unittest.TestCase):
    def test_c7_draft_passes_the_ticket_check(self):
        blueprint, ticket = F.draft(FIELD, SEATS)
        self.assertEqual([], check_tickets.check(blueprint, {"T1": ticket}))

    def test_t229_c22_the_blueprint_it_files_carries_a_building_cap_by_the_rule_for_one_ticket_of_an_hour(self):
        blueprint, _ = F.draft(FIELD, SEATS)
        self.assertIn("Building cap: $14", blueprint.splitlines())

    def test_n1_the_blueprint_it_files_says_that_nothing_new_is_paid_for(self):
        blueprint, _ = F.draft(FIELD, SEATS)
        self.assertEqual("$0", check_tickets.new_cost(blueprint))

    def test_c7_dry_run_prints_the_calls_with_the_ready_label(self):
        status, out, _ = run(args(), issues=[])
        self.assertEqual(0, status)
        self.assertIn("mason-blueprint", out)
        self.assertIn("mason-ticket", out)
        ready = [line for line in out.splitlines() if "mason-ready" in line]
        self.assertEqual(1, len(ready))
        self.assertIn("blueprint", ready[0].lower())

    def test_c7_dry_run_makes_no_call(self):
        calls = []
        with contextlib.redirect_stdout(io.StringIO()):
            F.main(args(), gh=lambda *a, **k: calls.append(a))
        self.assertEqual([], calls)

    def test_c8_ticket_tells_the_build_what_to_do(self):
        _, ticket = F.draft(FIELD, SEATS)
        low = " ".join(ticket.split()).lower()
        self.assertIn("building a file on three seats", low)
        self.assertIn("claude.md", low)
        self.assertIn("one pull request", low)
        self.assertIn("row in the domain table", low)
        self.assertIn("merge it, or leave it for the owner's yes, by the merge rule", low)
        for seat in SEATS:
            self.assertIn(seat, ticket)
        self.assertIn(FIELD, ticket)

    def test_c10_files_nothing_when_a_request_is_open(self):
        title = F.draft(FIELD, SEATS)[0].splitlines()[0].lstrip("# ")
        issues = [{"number": 41, "title": "Unrelated", "state": "open"},
                  {"number": 77, "title": title.upper(), "state": "open"}]
        status, out, _ = run(args(), issues=issues)
        self.assertEqual(0, status)
        self.assertIn("#77", out)
        self.assertNotIn("mason-ready", out)

    def test_c10_a_closed_request_does_not_block(self):
        title = F.draft(FIELD, SEATS)[0].splitlines()[0].lstrip("# ")
        status, out, _ = run(args(), issues=[{"number": 5, "title": title, "state": "closed"}])
        self.assertEqual(0, status)
        self.assertIn("mason-ready", out)

    def test_c6_no_github_says_nothing_was_filed(self):
        def down(*a, **k):
            raise OSError("no route to github")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = F.main(["--field", FIELD, "--seat", "A", "--seat", "B", "--seat", "C"], gh=down)
        text = (out.getvalue() + err.getvalue()).lower()
        self.assertNotEqual(0, status)
        self.assertIn("nothing was filed", text)
        self.assertIn("no file", text)

    def test_three_seats_are_required(self):
        status, _, err = run(["--field", FIELD, "--seat", "A", "--dry-run"], issues=[])
        self.assertEqual(2, status)
        self.assertIn("three seats", err)


if __name__ == "__main__":
    unittest.main()
