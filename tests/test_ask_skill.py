"""The vitruvian-ask skill and the rules over it (D527): the words Ask your agent's agent reads. What the engine
refuses is tested with the engine."""

import os
import unittest

import helpers

SKILLS = os.path.join(helpers.REPO, "agents", "skills")


def text_of(*parts):
    with open(os.path.join(SKILLS, *parts), encoding="utf-8") as f:
        return " ".join(f.read().split())


class SkillTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = text_of("vitruvian-ask", "SKILL.md")

    def test_named_for_its_prompt(self):
        self.assertTrue(self.skill.startswith("--- name: vitruvian-ask description: "))
        self.assertIn('Use when Vitruvian\'s "Ask your agent" prompt names this skill.', self.skill)

    def test_greets_and_waits(self):
        self.assertIn('Read the ask brief whole, then say only: "What would you like to know?"', self.skill)
        self.assertIn("Never open with a summary, advice or a list of what you see.", self.skill)

    def test_vitruvians_numbers_only(self):
        self.assertIn(
            "Never compute, convert, round, average or project one yourself, and never invent one.", self.skill
        )
        self.assertIn("**Trends are Vitruvian's.**", self.skill)

    def test_within_measuring_error_said(self):
        self.assertIn("A tape site's change with `beyond_measuring_error` false is within that site's", self.skill)
        self.assertIn("the change can be the tape rather than the body", self.skill)

    def test_read_only_commands(self):
        for verb in ("`ask-values METRIC", "`ask-weekly METRIC", "`ask-change METRIC --from YYYY-MM-DD"):
            self.assertIn(verb, self.skill)
        self.assertIn("Run no other Vitruvian command but `plan-brief` and `plan-check`", self.skill)

    def test_the_doctor_lines(self):
        self.assertIn("Anything clinical goes to their doctor", self.skill)
        self.assertIn("Never diagnose, never name a disease, never call a value abnormal", self.skill)
        self.assertIn("Never contradict a line in `health_notes`", self.skill)
        self.assertIn('the only plan is "See your doctor before starting."', self.skill)

    def test_the_web_without_their_numbers(self):
        self.assertIn("**Never put the user's numbers or health details in a search query or a URL**", self.skill)
        self.assertIn("Equipment advice may name products.", self.skill)
        self.assertIn("prices and availability come from the web as of today", self.skill)
        self.assertIn("When your harness can't search (offline, or a local model), say so", self.skill)

    def test_a_named_gym_by_its_name_and_town(self):
        """The skill sends the agent to a named gym's website; the list of what never goes in a search must not
        forbid the gym's own name and town, which finding it needs."""
        self.assertIn("A gym's own website may be found by the gym's name and town", self.skill)
        self.assertIn("that search carries only the gym, never anything of the user's health.", self.skill)
        self.assertNotIn("medication, name or town", self.skill)

    def test_never_writes_the_record(self):
        self.assertIn("Never create, edit or delete a file in the Vitruvian folder but `plan.json`", self.skill)
        self.assertIn("Add a document for a document, an export or a typed note", self.skill)

    def test_a_plan_change_through_plan_check(self):
        for words in (
            "Run `plan-brief`. It writes a fresh `plan-brief.json` in the folder: read it whole.",
            "Follow `vitruvian-coach`'s SKILL.md for the plan file, exactly as Make a plan does",
            "Write `plan.json`, run `plan-check`, and fix whatever it reports until it passes.",
            "Tell the user the new plan is on the Plan tab",
            "You never edit Your setup.",
        ):
            self.assertIn(words, self.skill)


class RulesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = text_of("vitruvian-rules.md")

    def test_ask_is_one_of_the_jobs(self):
        self.assertIn("and Ask your agent (answering the user's questions from the ask brief)", self.rules)
        self.assertIn("The ask brief is Vitruvian's own too.", self.rules)

    def test_no_numbers_in_a_search(self):
        self.assertIn("**Never put the user's numbers or health details in a web search or a URL.**", self.rules)


if __name__ == "__main__":
    unittest.main()
