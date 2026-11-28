"""Round 35, H3 (C1-3): a doctor's protein ceiling showed "Limits checked: 40 g protein cap" over a plan that stated
75 g. With an eGFR under 60 on record the kidney cap replaced the doctor's lower ceiling, so an obedient plan wrote 75 g
and a plan keeping the doctor's 40 g was refused; with no eGFR, "60 g at each of 4 meals… treat it as your minimum:
more is better" passed under the 60 g ceiling. Now the lower of the two wins, and the kidney cap's word rules hold any
protein ceiling. Every value is synthetic."""

import json
import os
import unittest

import helpers
import scenarios
from test_coach import HOME_GYM, coach_home, profile_save, read, save_profile, valid_plan
from test_lab_fallback import lab
from vitruvian import plan

FORTY = "Doctor said no more than 40 g protein a day"
SIXTY = "Doctor said no more than 60 g of protein a day"


def kidney_brief(limits):
    home = helpers.new_home()
    helpers.write_index(home, scenarios.mockup() + [lab("egfr", 55.0, "mL/min/1.73m2")])
    prof = json.loads(json.dumps(HOME_GYM)) | {"limits": limits}
    out, code = profile_save(home, prof)
    assert code == 0, out
    out, code = helpers.run(home, "plan-brief")
    assert code == 0, out
    assert os.path.exists(os.path.join(home, "plan-brief.json"))
    return read(home, "plan-brief.json")


class LowerCapWinsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = kidney_brief(FORTY)

    def test_the_brief_names_the_doctors_lower_figure(self):
        protein = self.b["nutrition"]["protein_g_per_day"]
        self.assertEqual((protein["high"], protein["text"]), (40, "40 g a day"))
        self.assertTrue(protein["kidney"])

    def test_the_doctors_figure_passes_and_the_kidney_cap_is_refused(self):
        food = valid_plan(self.b)["food"]
        self.assertTrue(food.startswith("Protein 40 g a day"), food)
        self.assertFalse([r for r in plan.check(valid_plan(self.b), self.b) if "protein" in r.lower()])
        over = plan.check(valid_plan(self.b, food=food.replace("40 g a day", "75 g a day")), self.b)
        self.assertTrue(any("75" in r for r in over), over)


class AnyCeilingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = save_profile(coach_home(), limits=SIXTY)

    def test_the_kidney_word_rules_hold_a_doctors_ceiling(self):
        base = valid_plan(self.b)["food"]
        for line in (
            "Get 60 g at each of 4 meals: treat it as your minimum, more is better.",
            "75 g is the least you should eat.",
            "Eat that much again after every session.",
        ):
            with self.subTest(line=line):
                got = plan.check(valid_plan(self.b, food=f"{base} {line}"), self.b)
                self.assertTrue(any("protein" in r.lower() for r in got), got)


if __name__ == "__main__":
    unittest.main()
