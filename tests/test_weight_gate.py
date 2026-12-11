"""Round 35, M14 (A-1): an 80 kg weigh-in from 2023 with a 105 cm waist today gave a plan: a hold, 34% body fat and
19 kg of muscle to build, where the same man at 100 kg today got a cut. A 40-day-old waist was gated; a 3-year-old
weight wasn't. Make a plan asks for a current weight now, held to the waist's own limit. Every value is synthetic."""

import unittest

import helpers
import scenarios
from test_coach import save_profile


class WeightGateTest(unittest.TestCase):
    def test_a_years_old_weight_is_named_and_never_blocks(self):
        home = helpers.new_home()
        entries = [
            helpers.entry("height", scenarios.H74, scenarios.d(1200), "onboarding"),
            helpers.entry("weight", 80.0, scenarios.d(1100), "apple_health"),
            helpers.entry("waist", 105.0, scenarios.d(0)),
        ]
        helpers.write_index(home, entries)
        save_profile(home)
        # the weigh-in is what is old, and is named (round 38, A-3), under Make a plan (round 63, amends D178)
        coach = helpers.run(home, "card")[0]["plan"]["coach"]
        self.assertTrue(coach["nudges"], coach)
        self.assertTrue(coach["nudges"][0]["text"].startswith("Your weight is from "), coach)
        out, code = helpers.run(home, "coach", check=False)
        self.assertEqual(code, 0, out)

    def test_a_current_weight_goes_on(self):
        home = helpers.new_home()
        entries = [
            helpers.entry("height", scenarios.H74, scenarios.d(1200), "onboarding"),
            helpers.entry("weight", 100.0, scenarios.d(2)),
            helpers.entry("waist", 105.0, scenarios.d(0)),
        ]
        helpers.write_index(home, entries)
        save_profile(home)
        out, code = helpers.run(home, "coach", check=False)
        self.assertNotIn("Check-in today", out.get("error", ""), out)


if __name__ == "__main__":
    unittest.main()
