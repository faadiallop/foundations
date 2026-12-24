import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_tickets as C  # noqa: E402

SLICE1 = """### T1: Follow the system setting
Blocked by: none

- **D1.** Read the system setting through the media query. Reason: it costs the reader nothing.
  - **C1.** The page follows the reader's system setting on first visit.
    - C1: tested through the browser, at the page.
"""

SLICE2 = """### T2: The switch
Blocked by: T1

- **D2.** Keep the choice in local storage. Reason: it needs no server.
  - **C2.** A switch in the header changes the theme at once.
    - C2: tested through the browser, at the page.
- **No decision.**
  - **C3.** The chosen theme is kept on the next visit.
    - C3: tested through the browser, with a second visit.
"""

HEAD = """# Dark mode

## What and why
Readers asked for a dark page.

Building cap: $8

## Slices

"""

BLUEPRINT = HEAD + SLICE1 + "\n" + SLICE2


def ticket(slice_text, blocked, title="Ticket"):
    return "# %s\n\n## What to build\nWhat the slice says.\n\n%s\n## Blocked by\n- %s\n" % (title, slice_text, blocked)


T1 = ticket(SLICE1, "none")
T2 = ticket(SLICE2, "T1")


def faults(blueprint=BLUEPRINT, **tickets):
    return C.check(blueprint, tickets or {"T1": T1, "T2": T2})


class Check(unittest.TestCase):
    def assertFault(self, found, wanted):
        self.assertTrue(any(wanted in line for line in found), "%r not in %r" % (wanted, found))

    def test_C1_good_drafts_in_the_slice_form_have_no_faults(self):
        self.assertEqual(faults(), [])

    def test_C2_a_separate_decisions_section_is_a_fault_that_names_the_slice_form(self):
        found = faults(BLUEPRINT.replace("## Slices", "## Decisions\n- **D1.** One. Reason: two.\n\n## Slices"))
        self.assertFault(found, 'blueprint: the "## Decisions" section is gone')
        self.assertFault(found, "slice form")

    def test_C2_a_separate_criteria_section_is_a_fault_that_names_the_slice_form(self):
        found = faults(BLUEPRINT.replace("## Slices", "## Criteria\n- **C1.** One.\n\n## Slices"))
        self.assertFault(found, 'blueprint: the "## Criteria" section is gone')
        self.assertFault(found, "slice form")

    def test_C2_a_separate_tested_section_is_a_fault_that_names_the_slice_form(self):
        found = faults(BLUEPRINT.replace("## Slices", "## Where each criterion is tested\n- C1: tested through x\n\n## Slices"))
        self.assertFault(found, 'blueprint: the "## Where each criterion is tested" section is gone')
        self.assertFault(found, "slice form")

    def test_C3_a_ticket_whose_slice_differs_by_one_word_is_a_fault(self):
        found = faults(T1=ticket(SLICE1.replace("on first visit", "on a first visit"), "none"), T2=T2)
        self.assertFault(found, "T1: its slice is not the blueprint's; copy it unchanged")

    def test_C3_a_reworded_slice_does_not_cover_its_criterion(self):
        found = faults(T1=ticket(SLICE1.replace("on first visit", "when it can"), "none"), T2=T2)
        self.assertFault(found, "C1 is in no ticket")

    def test_C3_a_ticket_without_its_slice_is_a_fault(self):
        self.assertFault(faults(T1="# T1\n\n## What to build\nSomething.\n\n## Blocked by\n- none\n", T2=T2),
                         "T1: no slice")

    def test_C3_spacing_inside_the_slice_does_not_matter(self):
        self.assertEqual(faults(T1=ticket(SLICE1.replace("on first visit", "on  first   visit"), "none"), T2=T2), [])

    def test_C3_a_ticket_with_no_slice_of_that_name_in_the_blueprint_is_a_fault(self):
        self.assertFault(faults(T1=T1, T2=T2, T3=ticket(SLICE1.replace("T1", "T3"), "T2")),
                         "T3: the blueprint has no slice of that name")

    def test_C4_a_decision_in_two_slices_in_different_words_is_a_fault(self):
        both = BLUEPRINT.replace("- **No decision.**", "- **D1.** Read the setting by script. Reason: it is faster.\n  - **C4.** The page loads at once.\n    - C4: tested through the browser.\n- **No decision.**")
        found = faults(both, T1=T1, T2=ticket("### T2" + both.split("### T2")[1], "T1"))
        self.assertFault(found, "D1 is in T1 and T2 in different words")

    def test_C4_a_decision_repeated_word_for_word_in_two_slices_passes(self):
        both = BLUEPRINT.replace("- **No decision.**", "- **D1.** Read the system setting through the media query. Reason: it costs the reader nothing.\n  - **C4.** The page loads at once.\n    - C4: tested through the browser.\n- **No decision.**")
        self.assertEqual(faults(both, T1=T1, T2=ticket("### T2" + both.split("### T2")[1], "T1")), [])

    def test_C5_a_decision_with_no_criterion_is_a_fault(self):
        lone = BLUEPRINT.replace("- **No decision.**", "- **D3.** A decision alone. Reason: none.\n- **No decision.**")
        self.assertFault(faults(lone, T1=T1, T2=ticket("### T2" + lone.split("### T2")[1], "T1")), "T2: D3 has no criterion")

    def test_C5_a_criterion_with_no_tested_through_line_is_a_fault(self):
        bare = BLUEPRINT.replace("    - C2: tested through the browser, at the page.\n", "")
        self.assertFault(faults(bare, T1=T1, T2=ticket("### T2" + bare.split("### T2")[1], "T1")),
                         'T2: C2 has no "tested through" line')

    def test_C6_a_criterion_under_no_decision_with_its_line_passes(self):
        self.assertEqual(faults(), [])
        self.assertIn("- **No decision.**", T2)

    def test_C6_a_criterion_under_no_decision_without_its_line_is_a_fault(self):
        bare = BLUEPRINT.replace("    - C3: tested through the browser, with a second visit.\n", "")
        self.assertFault(faults(bare, T1=T1, T2=ticket("### T2" + bare.split("### T2")[1], "T1")),
                         'T2: C3 has no "tested through" line')

    def test_C12_a_criterion_in_more_than_one_slice_is_a_fault(self):
        twice = BLUEPRINT.replace("- **No decision.**", "- **D3.** Another. Reason: why.\n  - **C1.** The page follows the reader's system setting on first visit.\n    - C1: tested through the browser, at the page.\n- **No decision.**")
        found = faults(twice, T1=T1, T2=ticket("### T2" + twice.split("### T2")[1], "T1"))
        self.assertFault(found, "C1 sits in more than one slice: T1, T2")

    def test_C7_a_criterion_in_no_ticket_is_a_fault(self):
        self.assertEqual(faults(T1=T1), ["C2 is in no ticket", "C3 is in no ticket"])

    def test_C7_a_skipped_number_is_a_fault(self):
        skip = BLUEPRINT.replace("**C2.**", "**C4.**").replace("- C2:", "- C4:")
        self.assertFault(faults(skip, T1=T1, T2=ticket("### T2" + skip.split("### T2")[1], "T1")),
                         "blueprint: the criteria skip C2")

    def test_C7_a_number_given_twice_in_a_slice_is_a_fault(self):
        dup = BLUEPRINT.replace("**C3.**", "**C2.**").replace("- C3:", "- C2:")
        self.assertFault(faults(dup, T1=T1, T2=ticket("### T2" + dup.split("### T2")[1], "T1")), "T2: C2 is given twice")

    def test_C7_a_slice_with_no_criterion_is_a_fault(self):
        bare = "### T3: Tidy up\nBlocked by: T2\n\nTidier code.\n"
        self.assertFault(faults(BLUEPRINT + "\n" + bare, T1=T1, T2=T2, T3=ticket(bare, "T2")), "T3: the slice has no criterion")

    def test_C7_a_blueprint_without_slices_is_a_fault(self):
        self.assertFault(faults("# Nothing\n\n## What and why\nNothing.\n"), "blueprint: no slices")

    def test_C7_a_blueprint_without_what_and_why_is_a_fault(self):
        self.assertFault(faults(BLUEPRINT.replace("## What and why\nReaders asked for a dark page.\n", "")),
                         'blueprint: no "## What and why" section')

    def test_C7_a_ticket_must_say_what_to_build(self):
        self.assertFault(faults(T1=T1.replace("What the slice says.\n", ""), T2=T2), 'T1: no "## What to build" section')

    def test_C7_a_ticket_must_say_what_blocks_it(self):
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

    def test_C7_a_blocker_that_is_no_draft_is_a_fault(self):
        self.assertFault(faults(T1=T1, T2=T2.replace("- T1", "- T7")), "T2: blocked by T7, which is not among the drafts")

    def test_C7_a_ticket_that_waits_on_itself_is_a_fault(self):
        self.assertFault(faults(T1=T1.replace("- none", "- T1"), T2=T2), "ring: T1 -> T1")

    def test_C7_a_ring_of_tickets_is_a_fault(self):
        self.assertFault(faults(T1=T1.replace("- none", "- T2"), T2=T2), "ring: T1 -> T2 -> T1")

    def test_C7_a_draft_with_another_name_is_a_fault(self):
        self.assertFault(faults(T1=T1, T2=T2, notes=T1), "notes: name each ticket draft")

    def test_C7_a_pick_line_in_no_ticket_is_a_fault(self):
        picked = BLUEPRINT.replace("Blocked by: none\n", "Blocked by: none\nPick: https://github.com/o/r/tree/mason/prototypes-7/b\n")
        self.assertFault(faults(picked), "no ticket carries the blueprint's Pick line")

    def test_C7_a_pick_line_in_a_ticket_passes(self):
        picked = BLUEPRINT.replace("Blocked by: none\n", "Blocked by: none\nPick: https://github.com/o/r/tree/mason/prototypes-7/b\n")
        t1 = ticket(SLICE1.replace("Blocked by: none\n", "Blocked by: none\nPick: https://github.com/o/r/tree/mason/prototypes-7/b\n"), "none")
        self.assertEqual(faults(picked, T1=t1, T2=T2), [])

    def test_C7_a_different_pick_line_is_a_fault(self):
        picked = BLUEPRINT.replace("Blocked by: none\n", "Blocked by: none\nPick: https://github.com/o/r/tree/mason/prototypes-7/b\n")
        t1 = ticket(SLICE1.replace("Blocked by: none\n", "Blocked by: none\nPick: https://github.com/o/r/tree/mason/prototypes-7/a\n"), "none")
        self.assertFault(faults(picked, T1=t1, T2=T2), "no ticket carries the blueprint's Pick line")

    def test_C7_a_pick_that_is_not_a_link_into_a_prototypes_branch_is_a_fault(self):
        for bad in ("https://example.com/page-b", "https://github.com/o/r/tree/main/b", "https://github.com/o/r/tree/mason/prototypes-x/b", "some words"):
            line = "Blocked by: none\nPick: %s\n" % bad
            picked = BLUEPRINT.replace("Blocked by: none\n", line)
            t1 = ticket(SLICE1.replace("Blocked by: none\n", line), "none")
            self.assertFault(faults(picked, T1=t1, T2=T2), "not a link into a mason/prototypes-<N> branch")

    def test_C7_a_link_into_a_prototypes_branch_passes(self):
        for good in ("https://github.com/o/r/tree/mason/prototypes-12", "https://github.com/o/r/blob/mason/prototypes-12/a/b.html"):
            line = "Blocked by: none\nPick: %s\n" % good
            picked = BLUEPRINT.replace("Blocked by: none\n", line)
            t1 = ticket(SLICE1.replace("Blocked by: none\n", line), "none")
            self.assertEqual(faults(picked, T1=t1, T2=T2), [])

    def test_t229_c22_a_blueprint_with_no_building_cap_is_a_fault_that_gives_both_forms(self):
        found = faults(BLUEPRINT.replace("Building cap: $8\n", ""))
        self.assertEqual(len(found), 1)
        self.assertFault(found, "Building cap: $N")
        self.assertFault(found, "Building cap: none, built in Duet")

    def test_t229_c22_either_form_of_the_line_passes(self):
        for good in ("Building cap: $22", "Building cap: $22.50", "`Building cap: $22`", "Building cap: none, built in Duet",
                     "Building cap: $22\r", "Building cap: $22\n\nSpending cap: $18"):
            with self.subTest(good=good):
                self.assertEqual(faults(BLUEPRINT.replace("Building cap: $8", good)), [])

    def test_t229_c22_no_other_line_stands_for_it(self):
        for bad in ("Building cap: $N", "Building cap: 22", "Building cap: $0", "Building cap: none", "Building cap: $1,000",
                    "Building cap: about $22", "Building cap: $22 or more", "Spending cap: $18",
                    "The building stops at Building cap: $22", "Building cap: $22\nBuilding cap: $30",
                    "Building cap: $22\nBuilding cap: none, built in Duet"):
            with self.subTest(bad=bad):
                self.assertFault(faults(BLUEPRINT.replace("Building cap: $8", bad)), "Building cap: $N")

    def test_C5_the_command_fails_a_criterion_without_its_line(self):
        bare = BLUEPRINT.replace("    - C2: tested through the browser, at the page.\n", "")
        code, out, _ = CommandLine().run_script(bare, {"T1": T1, "T2": ticket("### T2" + bare.split("### T2")[1], "T1")})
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
