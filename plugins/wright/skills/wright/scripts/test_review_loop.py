"""Tests for ticket #99, criteria C14 to C21: the review, findings, pull request and merge
rule in Wright's build step, bench and README. C22 is the two commands the criterion names.
Run: python3 -B -m unittest discover -s <this folder>

The rules are prose an agent follows, so the tests read the skill files and README as an
agent loads them; the criteria's words are the expected values."""

import unittest
from pathlib import Path

WRIGHT = Path(__file__).resolve().parent.parent
BUILD = (WRIGHT / "references" / "build.md").read_text(encoding="utf-8")
SKILL = (WRIGHT / "SKILL.md").read_text(encoding="utf-8")
README = (WRIGHT.parents[1] / "README.md").read_text(encoding="utf-8")


def flat(text):
    return " ".join(text.lower().split())


def review():
    return flat(BUILD.split("## Review")[1].split("### The reviewer's brief")[0])


def reviewer_brief():
    return flat(BUILD.split("### The reviewer's brief")[1].split("## The pull request")[0])


def pull_request():
    return flat(BUILD.split("## The pull request")[1])


def bench():
    return flat(SKILL.split("## The bench")[1])


def readme_line():
    return flat(README.split("## The line of work")[1].split("## Where things are")[0])


class Reviews(unittest.TestCase):
    def test_C14_every_review_covers_the_whole_work_by_a_fresh_reviewer(self):
        r = review()
        self.assertRegex(r, r"every review covers the whole work")
        self.assertRegex(r, r"fresh reviewer")

    def test_C14_each_finished_review_is_commented_on_the_blueprints_issue_and_counted_from_those(self):
        r = review()
        self.assertRegex(r, r"comments each finished review on the blueprint's issue")
        self.assertRegex(r, r"counts (the )?reviews from those comments")

    def test_C14_after_a_third_review_with_a_finding_to_mend_the_work_goes_on_the_bench_with_what_remains(self):
        r = review()
        self.assertRegex(r, r"after a third review that still raises a finding that must be mended[^.]*bench[^.]*what remains")


class Findings(unittest.TestCase):
    def test_C15_names_the_findings_that_must_be_mended(self):
        r = review()
        self.assertRegex(r, r"must be mended: a criterion not met, a test that would not fail if the behaviour broke, "
                            r"a broken rule of the repo, something built that no criterion asked for")

    def test_C15_every_other_finding_is_set_aside_with_a_one_line_reason_and_listed_in_the_pull_request(self):
        r = review()
        self.assertRegex(r, r"every other finding is set aside with a one-line reason and listed in the pull request")

    def test_C16_a_finding_is_a_comment_on_its_ticket_which_is_reopened(self):
        r = review()
        self.assertRegex(r, r"a finding is a comment on the ticket it belongs to")
        self.assertRegex(r, r"reopens that ticket")

    def test_C16_the_ticket_closes_when_its_builder_reports_the_mend_with_its_tests_passing(self):
        self.assertRegex(review(), r"closes when the builder reports the mend with its tests passing")

    def test_C16_no_issue_is_filed_for_a_finding_and_wright_runs_no_finding_command(self):
        r = review()
        self.assertRegex(r, r"no issue is filed for a finding")
        self.assertRegex(r, r"wright no longer runs a finding's command itself")
        self.assertNotRegex(flat(BUILD), r"file each one that stands as an issue")
        self.assertNotRegex(flat(BUILD), r"run each finding's command yourself")


class OpeningThePullRequest(unittest.TestCase):
    def test_C17_opens_when_the_last_review_raised_nothing_that_must_be_mended(self):
        p = pull_request()
        self.assertRegex(p, r"opens? (the|one) pull request when the last review raised nothing that must be mended")


class Merging(unittest.TestCase):
    def test_C18_waits_for_every_ci_check_to_finish_and_merges_only_when_all_passed(self):
        p = pull_request()
        self.assertRegex(p, r"waits until every ci check on the pull request has finished")
        self.assertRegex(p, r"merges only when all (of them )?have passed")

    def test_C18_then_tells_the_owner_what_was_merged_and_what_was_set_aside(self):
        self.assertRegex(pull_request(), r"tells the owner what was merged and what was set aside")

    def test_C18_waits_on_the_bench_when_it_changes_ci_configuration_foundations_or_a_repos_rule_holds_it(self):
        p = pull_request()
        self.assertRegex(p, r"waits on the bench for his yes when it changes the ci configuration "
                            r"\(what decides which checks run and what counts as passing\), "
                            r"changes anything in `foundations`, or is held by a repo's own rule")

    def test_C18_new_tests_and_dependency_changes_are_not_held(self):
        self.assertRegex(pull_request(), r"new tests and changes to dependencies are not held")

    def test_C18_a_repo_with_no_test_check_gets_one_added_by_the_pull_request(self):
        self.assertRegex(pull_request(), r"in a repo with no check that runs its tests, the pull request adds one")

    def test_C18_a_failed_check_goes_to_the_builder_of_the_ticket_at_fault(self):
        self.assertRegex(pull_request(), r"failed ci check goes to the builder of the ticket at fault")

    def test_C18_the_first_version_rule_that_every_pull_request_waits_is_gone(self):
        self.assertNotRegex(flat(BUILD), r"in this version wright merges only into its own branches")


class PaidChecks(unittest.TestCase):
    def test_C19_reviewer_runs_every_free_check_first(self):
        self.assertRegex(reviewer_brief(), r"run every free check first")

    def test_C19_paid_checks_the_blueprint_names_only_when_free_ones_raised_nothing_to_mend_under_its_cap(self):
        self.assertRegex(reviewer_brief(), r"run the paid checks the blueprint names only when the free ones raised nothing "
                                           r"that must be mended, under the spending cap the blueprint states")

    def test_C19_no_builder_and_no_wright_session_runs_a_paid_check(self):
        self.assertRegex(flat(BUILD), r"no builder and no wright session runs a paid check")
        self.assertNotRegex(reviewer_brief(), r"no builder and no wright session")


class Bench(unittest.TestCase):
    def test_C20_lists_what_waits_on_the_owner(self):
        b = bench()
        self.assertRegex(b, r"tickets and reviews that reached a limit")
        self.assertRegex(b, r"criteria that need a change")
        self.assertRegex(b, r"steps that need his word")
        self.assertRegex(b, r"held pull requests")

    def test_C20_no_longer_lists_reviewers_findings(self):
        b = bench()
        self.assertNotIn("finding", b)

    def test_C20_ticket_states_table_matches(self):
        t = flat(SKILL.split("| State |")[1].split("A ticket that has been")[0])
        self.assertRegex(t, r"on the bench \| open, labelled `wright-bench`")
        self.assertRegex(t, r"reopened \| open, with a comment giving the finding")


class Readme(unittest.TestCase):
    def test_C21_line_of_work_describes_the_loop_the_two_limits_and_the_merge_rule(self):
        s = readme_line()
        self.assertRegex(s, r"three reviews")
        self.assertRegex(s, r"three attempts")
        self.assertRegex(s, r"merges only when every ci check has passed")

    def test_C21_merging_is_no_longer_left_out(self):
        left_out = flat(README.split("## What this first version leaves out")[1].split("## Why the criteria")[0])
        self.assertNotRegex(left_out, r"\*\*merging\.\*\*")


if __name__ == "__main__":
    unittest.main()
