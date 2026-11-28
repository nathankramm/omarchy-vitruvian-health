"""A brief states every mass in its own unit (round 33, A-9). A US brief gave the energy figure's basis as "lean mass
77.7 kg" beside "171.3 lb" everywhere else, and the unit tracer accepts a kg figure from that text, so a US plan could
quote lean mass in kg. The basis now says it as the brief says every mass. Every value is synthetic."""

import json
import os
import unittest

import helpers
from test_coach import HOME_GYM, coach_home, profile_save


def basis(units):
    home = coach_home()
    profile_save(home, HOME_GYM)
    helpers.run(home, "--units", units, "plan-brief")
    with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
        return json.load(f)["nutrition"]["energy_kcal_per_day"]["basis"]


class UnitsTest(unittest.TestCase):
    def test_a_us_brief_says_lean_mass_in_lb(self):
        got = basis("us")
        self.assertRegex(got, r"^Katch–McArdle from lean mass [\d.]+ lb × ")
        self.assertNotIn(" kg", got)

    def test_a_metric_brief_in_kg(self):
        self.assertRegex(basis("metric"), r"^Katch–McArdle from lean mass [\d.]+ kg × ")


if __name__ == "__main__":
    unittest.main()
