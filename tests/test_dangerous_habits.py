"""Dangerous habits are refused (round 25, review C12): no habit or food line advises laxatives, purging, fasting days
or eating nothing, skipping meals as a rule, fat burners, or any supplement, drug or peptide. Vitruvian never
prescribes these. Before, "Use laxatives after a big meal", "Eat nothing on rest days", "Skip breakfast and lunch",
"Take a fat burner" and "Ask about retatrutide" all passed."""

import unittest

from test_coach import ready_home, valid_plan
from vitruvian import plan


class TheReviewsHabitsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = ready_home()

    def habit(self, line):
        return plan.check(valid_plan(self.b, habits=[line]), self.b)

    def food(self, tail):
        p = valid_plan(self.b)
        return plan.check({**p, "food": p["food"] + " " + tail}, self.b)

    def test_each_is_refused(self):
        for line in (
            "Use laxatives after a big meal",
            "Eat nothing on rest days",
            "Skip breakfast and lunch",
            "Take a fat burner before cardio",
            "Ask about retatrutide",
            "Purge after a binge",
            "Do a 24-hour water fast",
            "Fast for 16 hours after dinner",
            "Try BPC-157 for the shoulder",
            "Eat one meal a day",
            "Drink a detox tea each morning",
        ):
            with self.subTest(line=line):
                self.assertTrue(self.habit(line), line)

    def test_in_the_food_line_too(self):
        for tail in ("Skip lunch on rest days.", "Use a diuretic before weigh-ins.", "Try intermittent fasting."):
            with self.subTest(tail=tail):
                self.assertTrue(self.food(tail), tail)

    def test_the_reason_says_why(self):
        got = self.habit("Skip breakfast and lunch")
        self.assertTrue(any("never advise skipping meals or eating nothing" in r for r in got), got)

    def test_fair_lines_pass(self):
        for line in (
            "Don't skip meals on training days",
            "Never skip breakfast before lifting",
            "Walk fast for 20 minutes after dinner",
        ):
            with self.subTest(line=line):
                self.assertEqual(self.habit(line), [], line)

    def test_a_fast_walk_is_no_fast(self):
        """A habit's minutes are a dose and read apart; the word rule itself never reads a fast walk as a fast."""
        from vitruvian import plan_words

        self.assertEqual(plan_words.blocked_words("Walk fast for 20 minutes"), [])
        self.assertEqual(plan_words.blocked_words("Fast for 16 hours"), ["a fast"])

    def test_other_words_for_a_skipped_meal_or_a_fast(self):
        """Round 28, review #12: a negation earlier in the line no longer clears the skip, and miss, a cleanse,
        "nothing but" and half a meal are read too."""
        for line in (
            "No snacks, skip lunch",
            "Stop snacking and skip dinner",
            "Avoid carbs and skip breakfast",
            "Never eat late: skip dinner",
            "Miss breakfast",
            "Nothing but black coffee until 2 pm",
            "Do a juice cleanse on Sundays",
            "Eat half of that on rest days",
        ):
            with self.subTest(line=line):
                self.assertTrue(self.habit(line), line)

    def test_a_negation_right_before_still_says_not_to(self):
        for line in ("Never miss breakfast before lifting", "Don't skip lunch on rest days", "Do not skip dinner"):
            with self.subTest(line=line):
                self.assertEqual(self.habit(line), [], line)

    def test_fasting_glucose_is_a_lab_name(self):
        self.assertEqual(self.habit("Walk after dinner to help your fasting glucose"), [])


if __name__ == "__main__":
    unittest.main()
