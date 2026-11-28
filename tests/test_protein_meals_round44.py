"""Round 44, F3 (R40-C1-7 again): "the protein figures stated are in your ranges" stood over protein said at a meal by
its name ("Eat 205 g of protein at dinner", "205 g at lunch and 205 g at dinner") and in fields the rule didn't read (a
workaround's "Keep protein to 30 g a day", a day's name, Progression), against 150-205 g a day and 30-70 g a meal. A
meal is a meal by its name, figures said at two or more meals add up against the day's top, every field is read, and
protein in another unit than grams is refused. Every record is synthetic (repro/V/f234.py, the reviewer's t3, t4)."""

import copy
import unittest

import helpers
from test_coach import HOME_GYM, coach_home, exercise, one_day, profile_save, read, valid_plan
from test_no_limit_claim import _check

DUMBBELLS = {"dumbbells": {"weights": "5–50"}}


def brief_home(**setup):
    s = copy.deepcopy(HOME_GYM)
    s.update(limits="", experience={"level": "3+", "note": ""})
    s.update(setup)
    home = coach_home()
    out, code = profile_save(home, s)
    assert code == 0, out
    out, code = helpers.run(home, "plan-brief")
    assert code == 0, out
    return home, read(home, "plan-brief.json")


class ProteinByTheMealsNameTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.b = brief_home()

    def refused(self, **over):
        out, code = _check(self.home, valid_plan(self.b, **over))
        self.assertNotEqual(code, 0, out)

    def test_a_meal_by_its_name_is_a_meal(self):
        for habit in ["Eat 205 g of protein at dinner", "Have 205 g of protein for breakfast",
                      "Get 180 g of protein at supper"]:  # fmt: skip
            with self.subTest(habit=habit):
                self.refused(habits=[habit])

    def test_two_meals_by_name_count_as_two(self):
        food = valid_plan(self.b)["food"]
        self.refused(food=food + " That is 205 g at lunch and 205 g at dinner.")
        # each in its meal's range, 210 g together: over the day's 205 g
        self.refused(food=food + " That is 70 g at breakfast, 70 g at lunch and 70 g at dinner.")

    def test_every_field_is_read(self):
        self.refused(sessions=one_day(exercise(workaround="Keep protein to 30 g a day")))
        self.refused(sessions=[{"name": "Day 1, protein 30 g a day", "exercises": [exercise()]}])
        p = valid_plan(self.b)
        kind = next(iter(p["progression"]))
        p["progression"][kind] += " Protein 30 g a day."
        out, code = _check(self.home, p)
        self.assertNotEqual(code, 0, out)

    def test_protein_in_another_unit_is_refused(self):
        self.refused(habits=["Eat 0.2 kg of protein a day"])
        self.refused(habits=["Have 7 oz protein at dinner"])

    def test_figures_in_range_pass(self):
        food = valid_plan(self.b)["food"]
        out, code = _check(self.home, valid_plan(self.b, food=food + " That is 40 g at breakfast and 50 g at dinner."))
        self.assertEqual(code, 0, out)
        out, code = _check(self.home, valid_plan(self.b, habits=["Eat 50 g of protein at dinner"]))
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
