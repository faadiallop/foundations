"""Tests for ticket #90: the compare-before-committing rule (step 9) and Wright's step built on it.
Run: python3 -B -m unittest discover -s <this folder>

The rules are prose an agent follows, so the tests read the skill files; the
criterion's words are the expected values."""

import hashlib
import re
import unittest
from pathlib import Path

WRIGHT = Path(__file__).resolve().parent.parent
PLUGINS = WRIGHT.parent.parent.parent
PRINCIPLES = (PLUGINS / "domain-principles" / "skills" / "domain-principles" / "SKILL.md").read_text(encoding="utf-8")
SKILL = (WRIGHT / "SKILL.md").read_text(encoding="utf-8")
DESIGN = (WRIGHT / "references" / "design.md").read_text(encoding="utf-8")
BLUEPRINT = (WRIGHT / "references" / "blueprint.md").read_text(encoding="utf-8")
BUILD = (WRIGHT / "references" / "build.md").read_text(encoding="utf-8")
README = (PLUGINS / "wright" / "README.md").read_text(encoding="utf-8")

# Steps 1 to 8 as they stood before this ticket (git f239a51), compared by number and first words.
STEP_STARTS = {
    1: "**Name the domain, broad before narrow.**",
    2: "**Read that domain's reference file**",
    3: "**Say which principle drove a decision**",
    4: "**Flag conflicts.**",
    5: "**Look it up when unsure.**",
    6: "**Pass it on where it matters.**",
    7: "**Keep it proportionate.**",
    8: "**Prove a change.**",
}


def step(text, n):
    m = re.search(rf"^{n}\. (.*)$", text, re.M)
    return m.group(1) if m else ""


def section(text, heading):
    m = re.search(re.escape(heading) + r".*?\n(.*?)(?=\n## |\Z)", text, re.S)
    return m.group(1).lower() if m else ""


class CompareVersions(unittest.TestCase):
    def test_C1_step_9_three_versions_compared_credited_to_tan(self):
        s = step(PRINCIPLES, 9).lower()
        self.assertTrue(s, "no step 9")
        self.assertIn("no precedent in the codebase", s)
        self.assertIn("three", s)
        self.assertIn("differ in a way that matters", s)
        self.assertIn("mock-ups for a screen", s)
        self.assertIn("prototypes for an architecture", s)
        self.assertRegex(s, r"compare .*before committing")
        self.assertIn("lauren tan", s)
        self.assertIn("principle-exhaust-the-design-space", s)
        self.assertIn("prov. 18:17", s)

    def test_C2_steps_1_to_8_keep_numbers_and_wording(self):
        for n, start in STEP_STARTS.items():
            self.assertTrue(step(PRINCIPLES, n).startswith(start), n)
        self.assertIn("a one-line fix takes a line of proof.", step(PRINCIPLES, 8))

    def test_C3_blueprint_shows_three_versions_asks_writes_after_pick(self):
        s = section(BLUEPRINT, "## Show the competing versions")
        self.assertTrue(s)
        self.assertRegex(s, r"after he confirms the decisions")
        self.assertIn("exactly three", s)
        self.assertIn("mock-ups where the work has a screen", s)
        self.assertRegex(s, r"prototypes where .*architecture decision with no precedent")
        self.assertIn("which he wants", s)
        self.assertRegex(s, r"write the blueprint only then")

    def test_C4_blueprint_grounds_in_step_9_and_gives_no_reason_of_its_own(self):
        s = section(BLUEPRINT, "## Show the competing versions")
        self.assertRegex(s, r"step 9")
        for reason in ("because", "so that", "reason:", "since "):
            self.assertNotIn(reason, s)

    def test_C5_router_design_readme_name_prototypes_with_mockups(self):
        for name, text in (("SKILL", SKILL), ("design", DESIGN), ("README", README)):
            low = text.lower()
            self.assertRegex(low, r"prototypes? .{0,60}architecture", name)
        close = DESIGN.split("4. **Close.**")[1].lower()
        self.assertRegex(close, r"mock-ups.*prototypes|prototypes.*mock-ups")
        self.assertRegex(step(SKILL, 3).lower(), r"mock-ups.*prototypes|prototypes.*mock-ups")
        line = [l for l in README.splitlines() if l.startswith("2. ")][0].lower()
        self.assertRegex(line, r"prototypes")

    def test_C6_decisions_names_prototype_and_reviewer_compares_it(self):
        dec = [l for l in BLUEPRINT.splitlines() if l.startswith("2. `## Decisions`")][0].lower()
        self.assertRegex(dec, r"mock-up or prototype.*names the version he picks|names the version he picks.*prototype")
        rev = [l for l in BUILD.splitlines() if l.startswith("> 4.")][0].lower()
        self.assertIn("prototype", rev)
        self.assertIn("mock-up", rev)
        self.assertIn("compare", rev)

    def test_C7_readme_lists_exhaust_the_design_space(self):
        rows = [l for l in README.splitlines() if l.startswith("|") and "Lauren Tan" in l]
        self.assertTrue(any("principle-exhaust-the-design-space" in r for r in rows))


# Ticket #95 (cheapest check that fails without the change). Step 8's sentences and the
# other steps as they stood before it; the other steps are compared by SHA-256 of their text.
STEP_8_SENTENCES = [
    "Making a change is not proving it.",
    "Before you open a pull request or call the work done: a change that a test can measure brings one that fails without it; a change that no test can measure is compared with what it replaces or must match.",
    "Run the change on the real thing where it can be run, and show what it did; say what stays unproven and do not report that part as done.",
    "A passing test and your own word that it works are not the real thing's answer.",
    "Never change a check to suit the result.",
    "Scale it as step 7 says: a one-line fix takes a line of proof.",
]
STEP_HASHES = {
    1: "be638a7bde1224ceababdbdb99617da382a322ba41189700f7a2e171e9ebe38f",
    2: "45b33ed945306a5eeee8eae51a0c4d4c8ece29e8b90d8fafd91917ada1190a85",
    3: "2d71b53099f2058bb041f773a0f1536e3a69d6c35a3cb97a0844f9998ffe291e",
    4: "9056cb5f191916ac6d990872213fe52e5341df3e4efe153ab60f246876bbcf5b",
    5: "c1adb22e5b8f0dc8981a13e5801af49325a453f4d7016ffa94c975abfa24788d",
    6: "9df36d2fcf559a4b7e0382d7e69d29054cf9d95ffe13f4d89933ed4775760e0d",
    7: "6dd67c6221965033b1a4f67198a8bd17ea5ca9c38af8b6960176d0a008e1088f",
    9: "d412db51bd7e42eb5f26bcacae4a84ca08dbfa28590839d062cbbbc43f2acb1a",
}
CHEAPEST = ("Choose the cheapest check that fails without the change: a test that already exists, "
            "then a new test that runs as code, and an eval only where code cannot observe the "
            "behaviour, with its cost stated.")
KEEP = "Keep the check in the repo so that it runs again."


class CheapestCheck(unittest.TestCase):
    def test_C1_step_8_orders_checks_cheapest_first_with_eval_cost_stated(self):
        self.assertIn(CHEAPEST, step(PRINCIPLES, 8))

    def test_C1_cheapest_check_comes_straight_after_the_measurable_sentence(self):
        s = step(PRINCIPLES, 8)
        measurable = STEP_8_SENTENCES[1]
        self.assertIn(measurable + " " + CHEAPEST, s)

    def test_C2_step_8_keeps_the_check_in_the_repo(self):
        self.assertIn(CHEAPEST + " " + KEEP, step(PRINCIPLES, 8))

    def test_C3_other_steps_keep_wording_and_step_8_keeps_every_sentence(self):
        for n, h in STEP_HASHES.items():
            self.assertEqual(hashlib.sha256(step(PRINCIPLES, n).encode()).hexdigest(), h, n)
        for sentence in STEP_8_SENTENCES:
            self.assertIn(sentence, step(PRINCIPLES, 8))


if __name__ == "__main__":
    unittest.main()
