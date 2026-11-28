"""A value shown rounded to its ideal counts as met the way it is shown (round 25, review A7): a VO₂ max of 54.6 reads
"55" against an ideal of 55 and is met; 54.4 reads "54" and is not."""

import unittest

import helpers
import scenarios
from test_coach import HOME_GYM, profile_save, read


def vo2_met(value):
    home = helpers.new_home()
    helpers.write_index(
        home, scenarios.mockup() + [helpers.entry("vo2max", value, "2026-10-29", "apple_health", "mL/kg/min")]
    )
    out, code = profile_save(home, HOME_GYM)
    assert code == 0, out
    out, code = helpers.run(home, "plan-brief")
    assert code == 0, out
    return next(r for r in read(home, "plan-brief.json")["fitness"] if r["id"] == "vo2max")


class ShownAsMetTest(unittest.TestCase):
    def test_54_6_reads_55_and_is_met(self):
        row = vo2_met(54.6)
        self.assertEqual(row["latest"].split()[0], "55")
        self.assertIs(row["met"], True)

    def test_54_4_reads_54_and_is_not(self):
        self.assertIs(vo2_met(54.4)["met"], False)

    def test_55_is_met(self):
        self.assertIs(vo2_met(55.0)["met"], True)


if __name__ == "__main__":
    unittest.main()
