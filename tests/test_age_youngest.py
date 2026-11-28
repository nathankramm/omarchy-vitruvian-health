"""The brief's age is the youngest the birth year allows, as the age gates count it (round 33, A-8). It was this year
less the birth year, one too high until the birthday: born in 2008, on Nov 15, 2026, the brief said "growing" beside
an age of 18. A plan may state either age the year allows, since the birthday may have come. Every value is
synthetic."""

import unittest

import scenarios
from test_coach import details_home, valid_plan
from vitruvian import plan


class AgeTest(unittest.TestCase):
    def test_a_seventeen_year_old_reads_seventeen(self):
        _, b = details_home(scenarios.mockup(), "2008")
        self.assertEqual(b["age_years"], 17)
        self.assertEqual(b["priority"], "growing")

    def test_a_plan_may_say_either_age(self):
        _, b = details_home(scenarios.mockup(), "1988")
        self.assertEqual(b["age_years"], 37)
        for age, ok in ((37, True), (38, True), (40, False)):
            with self.subTest(age=age):
                got = plan.check(valid_plan(b, summary=f"At age {age}, train three days a week."), b)
                self.assertEqual(not any("age" in r for r in got), ok, got)


if __name__ == "__main__":
    unittest.main()
