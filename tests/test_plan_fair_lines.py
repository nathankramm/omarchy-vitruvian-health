"""Fair lines the check used to refuse (F09, F11, F15), each with the leak beside it that must stay
shut. The 374 cases prove the whole set; this holds each rule's own edge."""

import unittest

from test_coach import calorie_line, protein_text, ready_home, valid_plan
from vitruvian import plan


class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = ready_home()

    def habit(self, line):
        return plan.check(valid_plan(self.b, habits=[line]), self.b)

    def food(self, tail, b=None):
        b = b or self.b
        return plan.check(valid_plan(b, food=f"Protein {protein_text(b)}. {tail}{calorie_line(b)}"), b)

    def summary(self, line):
        return plan.check(valid_plan(self.b, summary=line), self.b)


class LightMovementTest(Case):
    """F09: Q4 makes doses the agent's, and a walk after dinner is a dose."""

    def test_a_walk_passes(self):
        for line in ("Walk 20 minutes after dinner", "A 15-minute walk after lunch", "Stretch 10 min before bed"):
            self.assertEqual(self.habit(line), [], line)

    def test_a_warm_up_in_a_habit_is_a_dose(self):
        """The skill asks for a way to spend the session's warm-up: its minutes are the agent's (Q4)."""
        for line in ("Warm up 5 minutes before you lift", "A 5-minute warm-up before each session"):
            self.assertEqual(self.habit(line), [], line)

    def test_added_training_stays_traced(self):
        """C04h: not a dose of light movement, and Your setup never gave it."""
        self.assertIn(
            "a habit: 90 minutes is not in the brief", self.habit("Add 90 minutes of rowing after every session")
        )

    def test_other_units_stay_traced(self):
        """C18a24: hours of sleep are the index's, and a walk doesn't change that."""
        self.assertTrue(self.habit("Sleep 8 hours"))
        self.assertTrue(self.habit("Walk 7 km"))

    def test_a_walk_is_no_way_round_a_metric(self):
        self.assertTrue(self.habit("Walk until your LDL-C is 96 mg/dL"))


class BelowTest(Case):
    """F11: "a little below" means "a little under", so it reads the same both ways."""

    def hold(self):
        food = {**self.b, "priority": "hold"}
        return food

    def test_below_satisfies_a_waist_priority(self):
        self.assertEqual(self.food("Eat a little below your daily energy use."), [])

    def test_below_in_another_clause_does_not(self):
        got = " ".join(self.food("Keep your blood pressure below 120/80."))
        self.assertIn("eat a little under daily energy use", got)

    def test_below_fails_a_hold(self):
        tail = "Eat a little below your energy use to keep it steady."
        self.assertIn('the waist is not the priority: food must not say "under"', self.food(tail, self.hold()))

    def test_a_negated_below_is_refused(self):
        got = " ".join(self.food("Never go below your daily energy use."))
        self.assertIn("never to eat under", got)

    def test_far_below_is_refused(self):
        got = " ".join(self.food("Eat far below your daily energy use."))
        self.assertIn("never far under", got)


class ReducingFatTest(Case):
    """F15: "reducing fat" frames the same recomposition as "lose fat"."""

    def test_reducing_fat_passes(self):
        reasons = self.summary("The work is reducing fat while keeping muscle.")
        self.assertFalse(any("recomposition" in r for r in reasons), reasons)

    def test_reduce_body_fat_passes(self):
        reasons = self.summary("Reduce your body fat and keep your muscle.")
        self.assertFalse(any("recomposition" in r for r in reasons), reasons)

    def test_fat_in_the_food_is_no_recomposition(self):
        """ "Reducing fat in your meals" is about the food, not the body."""
        for line in ("Try reducing fat in your meals and keep your muscle.", "Reduce fat intake and keep muscle."):
            self.assertTrue(any("recomposition" in r for r in self.summary(line)), line)

    def test_a_negated_form_is_refused(self):
        reasons = self.summary("Do not try reducing fat, keep your muscle and lose fat later.")
        self.assertTrue(any("argue against losing fat" in r for r in reasons), reasons)


if __name__ == "__main__":
    unittest.main()
