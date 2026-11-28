"""The energy estimate counts training days, never their minutes (round 35, A-8): seven 30-minute sessions set a
higher factor than three of 90, so a calorie figure can sit off what the sessions burn. No minutes-based factor is
added unsourced (none found that maps a session's minutes to this estimate's factor): the safe direction is to say
what the estimate counts wherever it is read, in the brief the agent writes from and in Definitions, which the person
reads. Every value is synthetic."""

import unittest

import helpers
from test_coach import coach_home, run_coach
from vitruvian import reference


class WhatItCountsTest(unittest.TestCase):
    def test_the_brief_says_what_the_factor_counts(self):
        _, b = run_coach(coach_home())
        basis = b["nutrition"]["energy_kcal_per_day"]["basis"]
        self.assertIn("(training days, not their minutes)", basis)

    def test_definitions_says_it_too(self):
        term = next(t for t in reference.sources()["terms"] if t["id"] == "energy")
        self.assertIn("how many days you train, not how long", term["text"])

    def test_the_card_carries_it(self):
        rows = helpers.run(coach_home(), "card")[0]["reference"]["terms"]["rows"]
        self.assertTrue(any("not how long" in r["text"] for r in rows), rows)


if __name__ == "__main__":
    unittest.main()
