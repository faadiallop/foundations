"""Tests for check_tickets.py. Run: python3 -B -m unittest discover -s <this folder>"""

import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_tickets as C  # noqa: E402

BLUEPRINT = """# Dark mode

## What and why
Readers asked for a dark page.

## Criteria
- **C1.** The page follows the reader's system setting on first visit.
- **C2.** A switch in the header changes the theme at once.
- **C3.** The chosen theme is kept on the next visit.

## Where each criterion is tested
- C1: tested through the browser, at the page.
- C2: tested through the browser, at the page.
- C3: tested through the browser, with a second visit.

## Slices
- T1: follow the system setting (C1). Blocked by: none
- T2: the switch, kept between visits (C2, C3). Blocked by: T1
"""

T1 = """# T1: Follow the system setting

## What to build
The page opens dark for a reader whose system is dark.

## Criteria
- **C1.** The page follows the reader's system setting on first visit.

## Tested through

- C1: tested through the browser, at the page.

## Blocked by
- none
"""

T2 = """# T2: The switch

## What to build
A switch in the header, remembered between visits.

## Criteria
- **C2.** A switch in the header changes the theme at once.
- **C3.** The chosen theme is kept on the next visit.

## Tested through

- C2: tested through the browser, at the page.
- C3: tested through the browser, with a second visit.

## Blocked by
- T1
"""


def faults(blueprint=BLUEPRINT, **tickets):
    return C.check(blueprint, tickets or {"T1": T1, "T2": T2})


class Check(unittest.TestCase):
    def assertFault(self, found, wanted):
        self.assertTrue(any(wanted in line for line in found), "%r not in %r" % (wanted, found))

    def test_good_drafts_have_no_faults(self):
        self.assertEqual(faults(), [])

    def test_a_criterion_in_no_ticket_is_a_fault(self):
        self.assertEqual(faults(T1=T1, T2=T2.replace("- **C3.** The chosen theme is kept on the next visit.\n", "")),
                         ["C3 is in no ticket"])

    def test_a_criterion_may_be_in_two_tickets(self):
        both = T2.replace("## Criteria\n", "## Criteria\n- **C1.** The page follows the reader's system setting on first visit.\n")
        both = both.replace("## Tested through\n\n", "## Tested through\n\n- C1: tested through the browser, at the page.\n")
        self.assertEqual(faults(T1=T1, T2=both), [])

    def test_a_criterion_the_blueprint_lacks_is_a_fault(self):
        extra = T1.replace("## Tested through", "- **C9.** The page also prints well.\n\n## Tested through")
        self.assertFault(faults(T1=extra, T2=T2), "T1: C9 is not a criterion of the blueprint")

    def test_a_reworded_criterion_is_a_fault_and_does_not_count(self):
        found = faults(T1=T1.replace("on first visit", "when it can"), T2=T2)
        self.assertFault(found, "T1: C1 is not in the blueprint's words")
        self.assertFault(found, "C1 is in no ticket")

    def test_spacing_inside_a_criterion_does_not_matter(self):
        self.assertEqual(faults(T1=T1.replace("on first visit", "on  first   visit"), T2=T2), [])

    def test_a_skipped_number_is_a_fault(self):
        self.assertFault(faults(BLUEPRINT.replace("**C2.**", "**C4.**")), "blueprint: the criteria skip C2")

    def test_a_number_given_twice_is_a_fault(self):
        self.assertFault(faults(BLUEPRINT.replace("**C2.**", "**C1.**")), "blueprint: C1 is given twice")

    def test_a_criterion_in_another_form_is_a_fault(self):
        self.assertFault(faults(BLUEPRINT.replace("- **C2.** A switch", "- C2: A switch")), "blueprint: write each criterion")
        wrapped = BLUEPRINT.replace("at once.", "at\n  once.")
        self.assertFault(faults(wrapped), "blueprint: write each criterion")

    def test_a_blueprint_without_criteria_is_a_fault(self):
        self.assertFault(faults("# Nothing\n\n## Slices\n- T1"), 'blueprint: no "## Criteria" section')
        self.assertFault(faults("# Nothing\n\n## Criteria\n\n## Slices\n"), "blueprint: no criteria")

    def test_a_ticket_without_criteria_is_a_fault(self):
        bare = "# T3: Tidy up\n\n## What to build\nTidier code.\n\n## Criteria\n\n## Tested through\n\n## Blocked by\n- T2\n"
        self.assertFault(faults(T1=T1, T2=T2, T3=bare), "T3: no criteria")

    def test_a_ticket_must_say_what_to_build(self):
        self.assertFault(faults(T1=T1.replace("The page opens dark for a reader whose system is dark.\n", ""), T2=T2),
                         'T1: no "## What to build" section')

    def test_a_ticket_must_say_what_blocks_it(self):
        self.assertFault(faults(T1=T1.split("## Blocked by")[0], T2=T2), 'T1: no "## Blocked by" section')
        self.assertFault(faults(T1=T1.replace("- none", "- nothing much"), T2=T2), "T1: \"Blocked by\" names no ticket")
        self.assertFault(faults(T1=T1, T2=T2.replace("- T1", "- none, or T1")), 'T2: "Blocked by" says both')

    def test_c9_a_blocker_in_another_repo_is_named_as_owner_repo_number(self):
        self.assertEqual(faults(T1=T1.replace("- none", "- faadiallop/other-repo#7"), T2=T2), [])

    def test_c9_a_ticket_may_wait_on_a_draft_and_an_issue_in_another_repo(self):
        self.assertEqual(faults(T1=T1, T2=T2.replace("- T1", "- T1\n- faadiallop/other-repo#7")), [])

    def test_c9_another_repo_does_not_stand_for_none(self):
        self.assertFault(faults(T1=T1.replace("- none", "- none, or faadiallop/other-repo#7"), T2=T2),
                         'T1: "Blocked by" says both')

    def test_c9_a_bare_number_is_not_an_issue_in_another_repo(self):
        self.assertFault(faults(T1=T1.replace("- none", "- other-repo#7"), T2=T2), "T1: \"Blocked by\" names no ticket")

    def test_a_blocker_that_is_no_draft_is_a_fault(self):
        self.assertFault(faults(T1=T1, T2=T2.replace("- T1", "- T7")), "T2: blocked by T7, which is not among the drafts")

    def test_a_ticket_that_waits_on_itself_is_a_fault(self):
        self.assertFault(faults(T1=T1.replace("- none", "- T1"), T2=T2), "ring: T1 -> T1")

    def test_a_ring_of_tickets_is_a_fault(self):
        self.assertFault(faults(T1=T1.replace("- none", "- T2"), T2=T2), "ring: T1 -> T2 -> T1")

    def test_a_draft_with_another_name_is_a_fault(self):
        self.assertFault(faults(T1=T1, T2=T2, notes=T1), "notes: name each ticket draft")


    def test_C5_a_blueprint_criterion_with_no_tested_through_line_is_a_fault(self):
        no_line = BLUEPRINT.replace("- C2: tested through the browser, at the page.\n", "")
        self.assertFault(faults(no_line), 'blueprint: C2 has no "tested through" line')

    def test_C5_a_line_in_the_old_shared_form_is_a_fault(self):
        old = BLUEPRINT.split("- C1: tested")[0] + "- C1, C2, C3: in the browser.\n\n## Slices\n"
        found = faults(old)
        for cid in ("C1", "C2", "C3"):
            self.assertFault(found, 'blueprint: %s has no "tested through" line' % cid)

    def test_C5_a_ticket_without_the_line_for_a_criterion_is_a_fault(self):
        lacking = T2.replace("- C3: tested through the browser, with a second visit.\n", "")
        self.assertFault(faults(T1=T1, T2=lacking), 'T2: C3 lacks its "tested through" line')

    def test_C5_a_ticket_with_no_tested_through_section_is_a_fault(self):
        bare = T1.split("## Tested through")[0] + "## Blocked by\n- none\n"
        self.assertFault(faults(T1=bare, T2=T2), 'T1: C1 lacks its "tested through" line')

    def test_C5_a_reworded_line_is_a_fault(self):
        reworded = T2.replace("with a second visit", "with two visits")
        self.assertFault(faults(T1=T1, T2=reworded), "T2: C3's \"tested through\" line is not in the blueprint's words")

    def test_C5_spacing_in_the_line_does_not_matter(self):
        self.assertEqual(faults(T1=T1.replace("at the page", "at   the page"), T2=T2), [])

    def test_C6_a_pick_line_in_no_ticket_is_a_fault(self):
        picked = BLUEPRINT.replace("## Criteria", "## Decisions\nPick: https://github.com/o/r/tree/wright/prototypes-7/b\n\n## Criteria")
        self.assertFault(faults(picked), "no ticket carries the blueprint's Pick line")

    def test_C6_a_pick_line_in_a_ticket_passes(self):
        picked = BLUEPRINT.replace("## Criteria", "## Decisions\nPick: https://github.com/o/r/tree/wright/prototypes-7/b\n\n## Criteria")
        t1 = T1.replace("## Criteria", "Pick: https://github.com/o/r/tree/wright/prototypes-7/b\n\n## Criteria")
        self.assertEqual(faults(picked, T1=t1, T2=T2), [])

    def test_C6_a_different_pick_line_is_a_fault(self):
        picked = BLUEPRINT.replace("## Criteria", "## Decisions\nPick: https://github.com/o/r/tree/wright/prototypes-7/b\n\n## Criteria")
        t1 = T1.replace("## Criteria", "Pick: https://github.com/o/r/tree/wright/prototypes-7/a\n\n## Criteria")
        self.assertFault(faults(picked, T1=t1, T2=T2), "no ticket carries the blueprint's Pick line")

    def test_C6_a_pick_that_is_not_a_link_into_a_prototypes_branch_is_a_fault(self):
        for bad in ("https://example.com/mockup-b", "https://github.com/o/r/tree/main/b", "https://github.com/o/r/tree/wright/prototypes-x/b", "some words"):
            picked = BLUEPRINT.replace("## Criteria", "## Decisions\nPick: %s\n\n## Criteria" % bad)
            t1 = T1.replace("## Criteria", "Pick: %s\n\n## Criteria" % bad)
            self.assertFault(faults(picked, T1=t1, T2=T2), "not a link into a wright/prototypes-<N> branch")

    def test_C6_a_link_into_a_prototypes_branch_passes(self):
        for good in ("https://github.com/o/r/tree/wright/prototypes-12", "https://github.com/o/r/blob/wright/prototypes-12/a/b.html"):
            picked = BLUEPRINT.replace("## Criteria", "## Decisions\nPick: %s\n\n## Criteria" % good)
            t1 = T1.replace("## Criteria", "Pick: %s\n\n## Criteria" % good)
            self.assertEqual(faults(picked, T1=t1, T2=T2), [])

    def test_C6_no_pick_line_in_the_blueprint_asks_nothing_of_tickets(self):
        self.assertEqual(faults(), [])

    def test_C5_the_command_fails_a_draft_without_the_line(self):
        code, out, _ = CommandLine().run_script(BLUEPRINT.replace("- C2: tested through the browser, at the page.\n", ""), {"T1": T1, "T2": T2})
        self.assertEqual(code, 1)
        self.assertIn('C2 has no "tested through" line', out)


class CommandLine(unittest.TestCase):
    def run_script(self, blueprint, tickets):
        with tempfile.TemporaryDirectory() as folder:
            paths = [Path(folder) / "blueprint.md"]
            paths[0].write_text(blueprint, encoding="utf-8")
            for name, text in tickets.items():
                paths.append(Path(folder) / (name + ".md"))
                paths[-1].write_text(text, encoding="utf-8")
            out, err = StringIO(), StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = C.main(["check_tickets.py"] + [str(p) for p in paths])
            return code, out.getvalue(), err.getvalue()

    def test_good_drafts_exit_0_with_the_counts(self):
        self.assertEqual(self.run_script(BLUEPRINT, {"T1": T1, "T2": T2}), (0, "ok: 3 criteria in 2 tickets\n", ""))

    def test_faults_exit_1_one_to_a_line(self):
        code, out, _ = self.run_script(BLUEPRINT, {"T1": T1})
        self.assertEqual((code, out), (1, "C2 is in no ticket\nC3 is in no ticket\n"))

    def test_a_call_without_tickets_exits_2_with_the_usage(self):
        err = StringIO()
        with redirect_stderr(err):
            self.assertEqual(C.main(["check_tickets.py", "blueprint.md"]), 2)
        self.assertIn("check_tickets.py BLUEPRINT.md T1.md", err.getvalue())

    def test_a_file_that_is_not_there_exits_2(self):
        err = StringIO()
        with redirect_stderr(err):
            self.assertEqual(C.main(["check_tickets.py", "/nowhere/blueprint.md", "/nowhere/T1.md"]), 2)
        self.assertIn("cannot read a draft", err.getvalue())


if __name__ == "__main__":
    unittest.main()
