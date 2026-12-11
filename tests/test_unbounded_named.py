"""What no bound holds is named, never claimed (round 33's KNOWN: the Hb and TSH doses, a new lifter's volume). Under
a hemoglobin of 11.2, below its range, a plan with every free lift at 0 reps in reserve and rower intervals passed
under the full checked line, and so did a new lifter's deadlift at 10 × 50 with no rest. A bound for either needs two
sources, and none is added unsourced: the safe direction is the Not checked line, on the tab, in its PDF and to the
agent. Every value is synthetic."""

import json
import unittest

import helpers
from test_coach import HOME_GYM, check, coach_home, run_coach, valid_plan
from test_lab_fallback import lab
from test_plan_notes import add, card
from vitruvian import read_yourself, views_plan


class UnboundedTest(unittest.TestCase):
    def test_the_doses_under_a_hemoglobin_line(self):
        home = coach_home()
        add(home, [lab("hemoglobin", 11.2, "g/dL")])
        _, b = run_coach(home)
        out, code = check(home, valid_plan(b))
        self.assertEqual(code, 0, out)
        said = read_yourself.LAB.format("hemoglobin")
        self.assertIn(said, out["read_yourself"])
        self.assertIn(said, card(home)["plan"]["read_yourself"])

    def test_a_new_lifters_volume(self):
        home = coach_home()
        setup = json.loads(json.dumps(HOME_GYM))
        setup["experience"] = {"level": "new", "note": ""}
        helpers.run(home, "profile-save", json.dumps(setup))
        helpers.run(home, "details-save", json.dumps({"birth_year": 1980}))
        _, b = run_coach(home)
        out, code = check(home, valid_plan(b))
        self.assertEqual(code, 0, out)
        self.assertIn(views_plan.NEW_LIFTER, card(home)["plan"]["not_checked"])

    def test_nothing_unbounded_adds_nothing(self):
        home = coach_home()
        _, b = run_coach(home)
        check(home, valid_plan(b))
        self.assertEqual(card(home)["plan"]["not_checked"], "")
        self.assertEqual(
            card(home)["plan"]["read_yourself"], read_yourself.LEAD.format("Left shoulder hurts pressing overhead")
        )


if __name__ == "__main__":
    unittest.main()
