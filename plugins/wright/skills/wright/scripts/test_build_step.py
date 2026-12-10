"""Tests for ticket #98, criteria C8 to C13: what the build step says.
Run: python3 -B -m unittest discover -s <this folder>

The rules are prose an agent follows, so the tests read the skill files as an agent
loads them; the criteria's words are the expected values."""

import unittest
from pathlib import Path

WRIGHT = Path(__file__).resolve().parent.parent
BUILD = (WRIGHT / "references" / "build.md").read_text(encoding="utf-8")
SKILL = (WRIGHT / "SKILL.md").read_text(encoding="utf-8")


def flat(text):
    return " ".join(text.lower().split())


def brief():
    return flat(BUILD.split("### The builder's brief")[1].split("## When a ticket")[0])


def steps():
    return flat(BUILD.split("## Each ticket, one after another")[1].split("### The builder's brief")[0])


def after_brief():
    return flat(BUILD.split("### The reviewer's brief")[0].split("## When a ticket")[1])


class BuilderBrief(unittest.TestCase):
    def test_C8_write_the_test_each_tested_through_line_names_and_no_unnamed_eval(self):
        b = brief()
        self.assertRegex(b, r"write the test each criterion's \"tested through\" line names")
        self.assertRegex(b, r"no eval the ticket does not name")

    def test_C8_no_leave_to_check_by_hand_in_place_of_a_test(self):
        self.assertNotRegex(brief(), r"in place of a test|check it on the real thing")

    def test_C8_stop_and_report_when_a_criterion_cannot_be_tested_that_way(self):
        self.assertRegex(brief(), r"cannot be tested that way, stop and report")

    def test_C11_three_different_attempts_then_stop_and_report(self):
        self.assertRegex(brief(), r"three different attempts to make a failing test pass")
        self.assertRegex(brief(), r"after the third[^.]*stop and report|stop and report after the third")


class Acceptance(unittest.TestCase):
    def test_C9_accepts_on_a_report_giving_per_criterion_test_failing_and_passing_output(self):
        s = steps()
        self.assertRegex(s, r"accept(s)? (the|a) ticket when the builder's report gives, for each criterion, "
                            r"the test its line names with its failing output before and its passing output after")

    def test_C9_wright_runs_no_test_itself(self):
        self.assertRegex(steps(), r"wright runs no test itself")
        self.assertNotRegex(steps(), r"the repo's whole suite and checks pass when you run them")


class Mending(unittest.TestCase):
    def test_C10_a_finding_goes_to_the_builder_of_its_ticket_by_message(self):
        t = flat(BUILD)
        self.assertRegex(t, r"a finding is a comment on the ticket it belongs to\.\*\* wright reopens that ticket and sends the mend to its builder")
        self.assertRegex(t, r"a message to the agent it started, not a new agent")

    def test_C10_new_builder_only_when_session_ended_and_brief_carries_what_went_wrong(self):
        t = flat(BUILD)
        self.assertRegex(t, r"only when the first can no longer be reached because its session has ended")
        self.assertRegex(t, r"brief carries what went wrong")

    def test_C10_the_fresh_builder_on_a_fresh_branch_rule_is_gone(self):
        self.assertNotRegex(flat(BUILD), r"fresh builder on a fresh branch")


class Bench(unittest.TestCase):
    def test_C11_after_the_third_attempt_the_ticket_goes_on_the_bench_and_unblocked_tickets_carry_on(self):
        t = flat(BUILD)
        self.assertRegex(t, r"builder stops after its third attempt[^.]*bench")
        self.assertRegex(t, r"carr(y|ies) on with the tickets it does not block")

    def test_C12_no_criterion_reworded_or_dropped(self):
        self.assertRegex(flat(BUILD), r"no criterion is reworded or dropped by wright or a builder")

    def test_C12_a_criterion_needing_change_goes_on_the_bench_with_the_recommended_answer(self):
        t = flat(BUILD)
        self.assertRegex(t, r"criterion judged to need a change goes on the bench with the answer wright recommends")
        self.assertRegex(t, r"while the rest of the work carries on")

    def test_C13_irreversible_or_outside_breaking_steps_go_on_the_bench_before_being_taken(self):
        t = flat(BUILD)
        self.assertRegex(t, r"cannot be undone, or that might break something that works today outside the work's own branch, "
                            r"goes on the bench before it is taken")


class Kept(unittest.TestCase):
    def test_models_branches_marking_and_three_hours_stay(self):
        self.assertIn("Builder model: `sonnet`", BUILD)
        self.assertIn("Reviewer model: `sonnet`", BUILD)
        self.assertIn("`wright/t<ticket number>`", BUILD)
        self.assertIn("`wright/b<blueprint number>`", BUILD)
        self.assertIn("`wright-building`", BUILD)
        self.assertIn("more than 3 hours", flat(BUILD))
        self.assertIn("more than 3 hours", flat(SKILL))


if __name__ == "__main__":
    unittest.main()
