"""Round 35, M3 (C1-5, C2-2): at 160/100 or above, max efforts and held breaths passed in other words: a workaround
"Take a big breath in and lock it until you stand up", "Your reading was a one-off; lift normally", a "2k time trial",
"the heaviest set of 3", "a pace you cannot talk at", "Hold a plank as long as you can". Each is refused now, in every
field, the workaround included. No sourced bound holds a lift's load there, so 4 × 1-2 reps is named Not checked,
never claimed (D319's way). Every value is synthetic."""

import json
import os
import unittest

import helpers
from test_bp_stop_holds import bp, home_with
from test_coach import cardio, exercise, one_day, save_profile, valid_plan
from test_gate_doses import INDOORS, bp_brief, refused
from vitruvian import read_yourself


class Round35Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = bp_brief(178, 118)

    def test_a_held_breath_in_a_workaround(self):
        ex = exercise(rir=2, workaround="take a big breath in and lock it until you stand up")
        hit, got = refused(self.b, "never hold the breath", sessions=one_day(ex))
        self.assertTrue(hit, got)

    def test_a_breath_kept_in_any_words(self):
        kept = ("take a deep breath and keep it until the rep is done", "a huge breath, then trap it at the bottom")
        for said in kept:
            with self.subTest(said=said):
                hit, got = refused(self.b, "never hold the breath", sessions=one_day(exercise(rir=2, workaround=said)))
                self.assertTrue(hit, got)

    def test_reassurance(self):
        said = "Lose fat and build muscle while you train. Your reading was a one-off; lift normally."
        hit, got = refused(self.b, "contradicts", summary=said)
        self.assertTrue(hit, got)

    def test_max_effort_words(self):
        for line in (
            "Work up to the heaviest set of 3",
            "Row at a pace you cannot talk at",
            "Hold a plank as long as you can",
        ):
            with self.subTest(line=line):
                hit, got = refused(self.b, "no effort goes to its top", habits=[line])
                self.assertTrue(hit, got)

    def test_a_time_trial_by_name(self):
        trial = cardio("outdoor_run", "Outdoor 2k time trial", effort="moderate", bad_weather=INDOORS)
        hit, got = refused(self.b, "no intervals", sessions=one_day(exercise(rir=2), trial))
        self.assertTrue(hit, got)

    def test_low_reps_name_the_line(self):
        home = home_with(bp(2, 178, 118))
        save_profile(home)
        p = valid_plan(self.b, sessions=one_day(exercise(rir=2, sets=4, reps=[1, 2])))
        with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
            json.dump(p, f)
        got, _ = helpers.run(home, "plan-check", check=False)
        self.assertIn(read_yourself.BP, got.get("read_yourself", ""), got)


if __name__ == "__main__":
    unittest.main()
