"""Round 57, R54-3: the protein cap's own reasons, each pinned where the plan-wide can't-read rule (D375) refuses the
same line first. Under the kidney cap and a doctor's ceiling a line is refused whatever it says, so a word list or a
day's total could go unread and only the reason would go. Every value is synthetic."""

import sys
import unittest

from test_coach import coach_home, save_profile, valid_plan
from test_lab_fallback import brief_with, lab
from vitruvian import plan

KIDNEY_WORDS = "the brief's kidney cap: never high protein, in any words"
CEILING_WORDS = "the protein ceiling in Your setup's Limits: never high protein, in any words"


class KidneyCapTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.brief = brief_with(lab("egfr", 55.0, "mL/min/1.73m2"))
        cls.base = valid_plan(cls.brief)["food"]

    def reasons(self, line):
        return plan.check(valid_plan(self.brief, food=f"{self.base} {line}"), self.brief)

    def assert_high_protein(self, lines):
        for line in lines:
            with self.subTest(line=line):
                self.assertIn(KIDNEY_WORDS, self.reasons(line))

    def test_shakes_powder_and_bars_are_more_protein(self):
        self.assert_high_protein(
            ("Add protein powder to your oats.", "Have one shake after training.", "A protein bar after the gym.")
        )

    def test_whey_and_casein_are_protein(self):
        self.assert_high_protein(("Whey after training.", "Casein before bed."))

    def test_at_least_is_a_floor(self):
        self.assert_high_protein(("Get at least 60 g.",))

    def test_protein_foods_by_the_count(self):
        self.assert_high_protein(("Eat two chicken breasts.", "Eat three eggs at breakfast.", "Four scoops in a day."))

    def test_the_figure_again_is_more(self):
        self.assert_high_protein(("Have that again at dinner.", "Eat it again later."))

    def test_named_meals_add_to_the_days_figure(self):
        self.assertIn(
            "protein must stay at 75 g a day or less (the brief's kidney cap): 80 is higher",
            self.reasons("40 g at breakfast, 40 g at lunch."),
        )

    def test_a_per_meal_figure_with_no_count_is_named(self):
        for line, said in (("20 g at each meal.", "20 g at each meal"), ("30 g per meal.", "30 g per meal")):
            with self.subTest(line=line):
                self.assertIn(
                    f"under the brief's kidney cap, \"{said}\" says no number of meals: give the day's protein, 75 g a "
                    "day or less",
                    self.reasons(line),
                )


class DoctorsCeilingTest(unittest.TestCase):
    def test_the_ceiling_in_limits_reads_words_too(self):
        """A doctor's ceiling in Limits is held as the kidney cap is: by its figure and by every word for more."""
        b = save_profile(coach_home(), limits="Doctor said no more than 60 g protein a day")
        base = valid_plan(b)["food"]
        for line in ("Have that again at dinner.", "Get at least 50 g."):
            with self.subTest(line=line):
                self.assertIn(CEILING_WORDS, plan.check(valid_plan(b, food=f"{base} {line}"), b))


if __name__ == "__main__":
    sys.exit(unittest.main())
