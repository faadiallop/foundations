import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mason_stop as S  # noqa: E402

OWNER = "faadiallop"


def issue(number, labels, state="open"):
    return {"number": number, "state": state, "labels": [{"name": n} for n in labels]}


def ticket(number, labels=(), state="open"):
    return issue(number, ["mason-ticket", *labels], state)


class C8StopBenchesBuilding(unittest.TestCase):

    def test_c8_building_ticket_goes_on_the_bench(self):
        moves = S.stopped([ticket(11, ["mason-building"])], OWNER)
        self.assertEqual([m["number"] for m in moves], [11])
        self.assertEqual(moves[0]["remove"], "mason-building")
        self.assertEqual(moves[0]["add"], "mason-bench")

    def test_c8_comment_says_the_run_ended_and_names_the_owner(self):
        comment = S.stopped([ticket(11, ["mason-building"])], OWNER)[0]["comment"]
        self.assertIn("ended", comment)
        self.assertIn("@" + OWNER, comment)

    def test_c8_comment_says_only_what_holds_after_a_green_run_too_neither_failure_nor_time_limit(self):
        comment = S.stopped([ticket(11, ["mason-building"])], OWNER)[0]["comment"].lower()
        for word in ("fail", "time limit", "timed out", "two hours"):
            self.assertNotIn(word, comment)

    def test_c8_closed_ticket_stays_closed_and_untouched(self):
        closed = ticket(12, ["mason-building"], state="closed")
        self.assertEqual(S.stopped([closed], OWNER), [])

    def test_c8_unstarted_ticket_stays_ready(self):
        self.assertEqual(S.stopped([ticket(13)], OWNER), [])

    def test_c8_only_the_building_ones_among_many(self):
        issues = [ticket(11, ["mason-building"]), ticket(12, state="closed"), ticket(13),
                  ticket(14, ["mason-bench"]), ticket(15, ["mason-building"]),
                  issue(10, ["mason-blueprint"])]
        self.assertEqual([m["number"] for m in S.stopped(issues, OWNER)], [11, 15])

    def test_c8_a_pull_request_is_not_a_ticket(self):
        pr = {**ticket(16, ["mason-building"]), "pull_request": {}}
        self.assertEqual(S.stopped([pr], OWNER), [])


if __name__ == "__main__":
    unittest.main()
