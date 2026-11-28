"""The tape estimate is withheld outside the body-fat metric's bounds at either end (round 33, A-10). Under 2% it was
withheld as outside the equation's population (M-88); over 60%, the same metric's upper bound, it was shown and fed a
cut: 180 cm, 300 kg and a 160 cm waist read 73% and 206 kg of fat to lose. Now neither end shows a number, and the
oracle agrees. Every value is synthetic."""

import datetime as dt
import unittest

import helpers
import oracle_vitruvian as oracle
from helpers import entry

TODAY = "2026-10-30"


def card_of(weight_kg, waist_cm):
    rows = [entry("height", 180.0, TODAY, "onboarding"), entry("weight", weight_kg, TODAY, "quick")]
    rows.append(entry("waist", waist_cm, TODAY))
    home = helpers.new_home()
    helpers.write_index(home, rows)
    return helpers.run(home, "card", today=TODAY)[0], rows


class BoundsTest(unittest.TestCase):
    def test_over_sixty_percent_is_withheld(self):
        card, rows = card_of(300.0, 160.0)
        self.assertIsNone(card["numbers"]["body_fat_pct"])
        self.assertEqual(oracle.body_fat(rows, dt.date.fromisoformat(TODAY)), (None, None))

    def test_inside_the_bounds_is_shown(self):
        card, rows = card_of(95.0, 100.0)
        pct, _ = oracle.body_fat(rows, dt.date.fromisoformat(TODAY))
        self.assertAlmostEqual(card["numbers"]["body_fat_pct"], pct, places=6)


if __name__ == "__main__":
    unittest.main()
