"""Tests for ticket #97, criteria C4 and C7: what the blueprint step says.
Run: python3 -B -m unittest discover -s <this folder>

The rules are prose an agent follows, so the tests read the skill files and the
README as an agent loads them; the criteria's words are the expected values."""

import re
import unittest
from pathlib import Path

WRIGHT = Path(__file__).resolve().parent.parent
README = (WRIGHT.parents[1] / "README.md").read_text(encoding="utf-8")
SKILL = (WRIGHT / "SKILL.md").read_text(encoding="utf-8")
BLUEPRINT = (WRIGHT / "references" / "blueprint.md").read_text(encoding="utf-8")


def flat(text):
    return " ".join(text.lower().split())


class TestedThrough(unittest.TestCase):
    def test_C4_every_settled_behaviour_becomes_a_criterion(self):
        self.assertRegex(flat(BLUEPRINT), r"every behaviour the owner settled on becomes a criterion")

    def test_C4_every_criterion_gets_one_tested_through_line_chosen_by_step_8(self):
        section = flat(BLUEPRINT.split("4. `## Where each criterion is tested`")[1].split("5. `## Slices`")[0])
        self.assertIn("- c1: tested through <what>", section)
        self.assertRegex(section, r"every criterion one line|one line (a|per|for each) criterion")
        self.assertRegex(section, r"step 8 of `?domain-principles`?")

    def test_C4_the_ticket_form_has_a_tested_through_section(self):
        tickets = SKILL.split("## Tickets")[1].split("The tickets carry the whole state")[0]
        self.assertIn("`## Tested through`", tickets)
        self.assertRegex(flat(tickets), r"blueprint's line for each of its criteria, word for word")

    def test_C4_the_blueprint_step_has_the_draft_copy_the_lines_and_the_check_fail_without_them(self):
        draft = flat(BLUEPRINT.split("1. **Draft.**")[1].split("3. **File the blueprint**")[0])
        self.assertIn("tested through", draft)
        self.assertRegex(draft, r"word for word")

    def test_C4_a_pick_is_a_line_in_decisions_and_in_each_ticket_that_builds_it(self):
        text = flat(BLUEPRINT)
        self.assertIn("`pick: <link>`", text)
        self.assertRegex(text, r"each ticket that builds the screen or the architecture")

    def test_C4_the_old_three_versions_approval_and_filing_stay(self):
        text = flat(BLUEPRINT)
        for kept in ("exactly three competing versions", "he approves it once", "## file it and cut the tickets"):
            self.assertIn(kept, text)

    def test_C4_the_readme_says_the_check_holds_the_tested_through_lines(self):
        self.assertRegex(flat(README), r"tested through")


class RepoRules(unittest.TestCase):
    def rules(self):
        m = re.search(r"read the repo's own rules before writing[^\n]*", flat(BLUEPRINT))
        return m.group(0) if m else ""

    def test_C7_read_the_repos_own_rules_before_writing(self):
        self.assertTrue(self.rules(), "no sentence tells the blueprint step to read the repo's own rules before writing")

    def test_C7_they_win_over_wrights_defaults_on_five_things(self):
        r = flat(BLUEPRINT)
        self.assertRegex(r, r"win over wright's defaults on branches, commits, pull requests, checks and who may merge")

    def test_C7_slices_name_each_pull_request_where_the_rules_force_more_than_one(self):
        self.assertRegex(flat(BLUEPRINT), r"slices name each pull request where the rules force more than one")

    def test_C7_they_cannot_loosen_the_criteria_or_the_loops_limits(self):
        self.assertRegex(flat(BLUEPRINT), r"cannot loosen the criteria or the loop's limits")


if __name__ == "__main__":
    unittest.main()
