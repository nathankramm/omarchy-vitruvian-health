"""The agent's skills and the prompts that name them: the words the agent reads. What a rule refuses
is tested with the rule."""

import os
import unittest

import helpers
import scenarios
from test_coach import coach_home, run_coach, text_of

# Vitruvian's own bookkeeping: nothing in these bears on what a plan says; the plan file's example
# copies brief_id
NOT_FOR_THE_AGENT = {"format", "brief_id"}


def skill():
    return text_of("agents", "skills", "vitruvian-coach", "SKILL.md")


def built_brief():
    return run_coach(coach_home())[1]


class EveryValueIsCurrentTest(unittest.TestCase):
    """D185: staleness lives in the display, so the skill says nothing of a value's age."""

    def test_no_old_values_section(self):
        self.assertNotIn("Old values", skill())

    def test_no_phrase_and_no_ask_for_a_new_check_in(self):
        for words in ("`stale`", "stale phrase", "take a new check-in", 'measurements"', "last measured"):
            self.assertNotIn(words, skill())


class StageEightLinesTest(unittest.TestCase):
    """What the first re-bench found the skill didn't ask for. Each line leaves the choice to the agent."""

    def text(self):
        return " ".join(skill().split())

    def test_the_summary_is_not_stuffed_with_the_top_sites(self):
        """It taught to S3 and pushed them into the summary, which X11 rejected (8-review). S3 reads focus."""
        self.assertNotIn("The three sites furthest from their ideal", self.text())

    def test_the_waist_since_the_last_plan_is_said(self):
        self.assertIn("say how far the waist moved", self.text())

    def test_a_calorie_figure_is_the_agents_and_named_with_fat_to_lose(self):
        """D183: asking for one put the range's floor in 10 of 10 waist plans, because only the ends traced.
        D184 made any figure inside the range the agent's; D190 asks for one with fat to lose."""
        text = self.text()
        self.assertIn("State one daily calorie figure from `intake_kcal_per_day` when `gaps.fat_to_lose`", text)
        self.assertIn("Any figure inside it is your choice", text)
        self.assertNotIn("give that a number", text)
        self.assertNotIn("the low end, 2,350 kcal", text)

    def test_a_progression_answers_what_changes_next_time_and_nothing_more(self):
        """The bar is what to do today and what changes next time, and nothing more (2026-11-09). A
        set that falls short is part of next time: the judge marked every plan down that left it out (D190). It is
        said once for the whole Progression, not once per kind (2026-11-09, D193)."""
        self.assertIn(
            "Say what a set that falls short changes once, in the first line, for every kind, not in each line.",
            self.text(),
        )
        self.assertEqual(self.text().count("falls short"), 1)
        self.assertIn("when by what today's dose shows, never by the calendar", self.text())
        self.assertIn("Added minutes stop at the setup's minutes per session", self.text())
        # D193: the room 220 characters give goes to a stall and the top weight, and nothing else
        self.assertIn(
            "You may add one more clause, only for when progress stalls (for example, after two sessions short)"
            " and for what to do at the setup's top weight.",
            self.text(),
        )
        self.assertIn("Each exercise answers two questions and nothing more", self.text())

    def test_a_habit_tied_to_a_session_counts_toward_it(self):
        """Round 10's P6 went past its minutes on one; the agent should hear it before the check says so."""
        self.assertIn("A habit tied to a session", self.text())
        self.assertIn("counts toward that session's minutes; a habit at another time does not", self.text())

    def test_a_workaround_stays_short(self):
        """One note repeated on six moves buried the real cues, and took P6-rewrite past S11 (round 9)."""
        self.assertIn("A few words each, and never the same note twice", self.text())

    def test_no_line_asks_for_a_portion(self):
        """Tried in the loop round and no plan used it: a line that does nothing goes."""
        self.assertNotIn("portion looks like", self.text())

    def test_a_habit_goes_to_no_ideal_already_met(self):
        """Steps and sleep already met took a habit while blood pressure went unsaid (round 9); round 25 folds it
        into the focus line, since "what the index still lacks" sent a balance habit to an unmet one-leg stand."""
        self.assertIn("never a fitness test or an ideal already met", self.text())

    def test_the_new_lines_name_no_figure_to_copy(self):
        """The agents copied "add 5 lb" (8-review): these give no example."""
        start = self.text().index("**progression**")
        self.assertNotIn(" lb", self.text()[start : start + 420])

    def test_the_rounds_are_vitruvians(self):
        self.assertIn("Vitruvian works out the whole rounds that fit your minutes and shows them", self.text())

    def test_a_one_sided_move_says_so(self):
        self.assertIn('says so in its `name` ("Dead bug, each side")', self.text())

    def test_habits_are_written_new_too(self):
        self.assertIn("Write the summary, food and habits new", self.text())

    def test_progression_says_how_much(self):
        self.assertIn("names the step's size (a number with its unit, or the next dumbbell, plate or pin)", self.text())

    def test_the_skill_names_no_increment(self):
        """X1: "add 5 lb" in Vitruvian's voice is an increment, and the agents copied it (the morning review)."""
        self.assertNotIn("add 5 lb", self.text())

    def test_bodyweight_moves_have_a_way_forward(self):
        self.assertIn(
            "`lifts` (a lift with a load), `bodyweight`, `holds` (holds, carries, sled work), `cardio`", self.text()
        )

    def test_a_habit_serves_the_focus(self):
        """2026-11-09: a habit must serve the plan's focus; none is better than filler. Said once."""
        self.assertIn(
            "A habit serves the plan's focus, never a fitness test or an ideal already met; "
            "none is better than filler.",
            self.text(),
        )
        # round 25: "Spend them on what the index still lacks" sent a balance habit to an unmet one-leg stand
        self.assertNotIn("what the index still lacks", self.text())
        self.assertEqual(self.text().count("none is better than filler"), 1)

    def test_a_habit_adds_what_the_rest_does_not_say(self):
        """D190: "Row easy after each lifting day" and "Protein at every meal" said again what the plan said."""
        self.assertIn("A habit adds what the days and Food don't already say, or there is none.", self.text())
        self.assertEqual(self.text().count("A habit adds what"), 1)

    def test_the_warm_up_is_said_once(self):
        self.assertIn("say once, in a habit, how to spend them", self.text())


class BriefPartsTest(unittest.TestCase):
    def test_the_skill_names_every_brief_key(self):
        text = skill()
        for key in set(built_brief()) - NOT_FOR_THE_AGENT:
            self.assertIn(f"`{key}`", text, key)

    def test_the_agent_reads_only_the_brief(self):
        self.assertIn("Never read a `plan.json`", skill())

    def test_the_catalog_is_only_what_this_setup_allows(self):
        self.assertIn("`exercises`: the catalog this setup allows, and nothing more is needed from it.", skill())

    def test_only_weights_the_person_owns(self):
        """D181: "kettlebell, 75 lb" read as bells up to 75 lb, and a beginner got a 75 lb press."""
        text = " ".join(skill().split())
        self.assertIn("prescribe only weights the person owns", text)
        self.assertIn(
            "If the only weight is too heavy for an exercise at their level, choose a different exercise.", text
        )

    def test_a_range_is_any_weight_between_its_ends(self):
        self.assertIn("`range` is an adjustable item", " ".join(skill().split()))

    def test_doses_are_the_agents_and_index_numbers_are_not(self):
        text = skill()
        self.assertIn("Never compute, convert or round an index number.", text)
        self.assertIn("Doses are yours", text)


class LabsLineTest(unittest.TestCase):
    def test_the_note_does_not_invite_iron(self):
        self.assertNotIn("never suggest iron unless", skill())

    def test_range_status_is_named(self):
        self.assertIn("`range_status`", skill())


class RewriteTest(unittest.TestCase):
    def test_rewriting_says_what_stays_and_what_is_new(self):
        text = skill()
        self.assertIn("## Rewriting a plan", text)
        self.assertIn("keep the\nexercises that still fit", text)
        self.assertIn("Write the\nsummary, food and habits new", text)


class OrderTest(unittest.TestCase):
    def test_the_stop_flag_comes_before_the_missing_setup(self):
        text = skill()
        self.assertLess(text.index("A stop\nflag comes first"), text.index("fill in Your setup on the Plan tab"))


class NotMeasuredTest(unittest.TestCase):
    def test_what_is_missing_is_said_once_and_never_filled_in(self):
        text = skill()
        self.assertIn("**What isn't measured.**", text)
        self.assertIn("Never fill one in. An ideal is not a reading.", text)


class LastingContextTest(unittest.TestCase):
    def test_lasting_context_goes_in_limits_only(self):
        text = skill()
        self.assertIn("belongs in Your setup's Limits: say so once.", text)
        self.assertNotIn("or in a document added to Vitruvian", text)


class CadenceTest(unittest.TestCase):
    def test_a_plan_never_sets_how_often_to_measure(self):
        """The owner's rule: "Weigh in weekly" stays refused, and the skill says why."""
        self.assertIn("Weigh-ins and check-ins\n  follow Vitruvian's own schedule", skill())


class IntakeTest(unittest.TestCase):
    def test_a_different_unit_holds_nothing(self):
        """D170 took that row out; the skill still said it (K16)."""
        self.assertNotIn("a different unit", text_of("agents", "skills", "vitruvian-intake", "SKILL.md"))

    def test_the_add_prompt_names_the_dictionary(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, code = helpers.run(home, "add-text", "BP 128/82 this morning")
        self.assertEqual(code, 0, out)
        self.assertIn(os.path.join("data", "dictionary.json"), " ".join(out["command"]))


if __name__ == "__main__":
    unittest.main()
