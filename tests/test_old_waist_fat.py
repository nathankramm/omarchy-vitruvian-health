"""An old waist never turns every kilogram since into fat (round 35, A-11; R27-#25). The estimate holds the lean mass
the waist and its own week's weight gave and lets the weight since move only the fat; a man who taped once at 110 kg
and 110 cm and whose scale kept importing read "4%", "Fat to lose none" and "Muscle to build none" at 80 kg 400 days
on. The weight since moves the fat only while the waist is current, its own 28-day limit (D185); past it, the weight
shown on that last day does. The oracle reckons it the same way. Every value is synthetic."""

import datetime as dt
import unittest

import helpers
import oracle_vitruvian as oracle
from helpers import entry

TODAY = "2026-11-15"


def at(days_ago):
    return (dt.date.fromisoformat(TODAY) - dt.timedelta(days=days_ago)).isoformat()


def card_and_oracle(rows):
    home = helpers.new_home()
    helpers.write_index(home, rows)
    card, _ = helpers.run(home, "card", today=TODAY)
    pct, kind = oracle.body_fat(rows, dt.date.fromisoformat(TODAY))
    return card, pct, kind


class OldWaistTest(unittest.TestCase):
    def rows(self, waist_ago, *weights):
        rows = [entry("height", 180.0, at(900), "onboarding"), entry("waist", 110.0, at(waist_ago), "checkin")]
        return rows + [entry("weight", kg, at(ago), "quick") for kg, ago in weights]

    def test_400_days_on_the_fat_is_the_waist_s_own(self):
        card, mine, kind = card_and_oracle(self.rows(400, (110.0, 400), (80.0, 0)))
        self.assertEqual(kind, "estimate")
        engine = card["numbers"]["body_fat_pct"]
        self.assertAlmostEqual(engine, mine, places=6)
        # the waist's own day's figure (about 30%), never the 4% of 30 kg counted as fat
        self.assertGreater(engine, 25.0)
        self.assertGreater(card["numbers"]["fat_to_lose_kg"], 0)

    def test_weight_lost_while_the_waist_is_current_still_moves_it(self):
        card, mine, _ = card_and_oracle(self.rows(20, (110.0, 20), (104.0, 0)))
        engine = card["numbers"]["body_fat_pct"]
        self.assertAlmostEqual(engine, mine, places=6)
        lean = 110.0 * (1 - oracle.body_fat(self.rows(0, (110.0, 0)), dt.date.fromisoformat(TODAY))[0] / 100)
        self.assertAlmostEqual(engine, 100 * (104.0 - lean) / 104.0, places=6)

    def test_past_the_limit_the_last_current_day_s_weight(self):
        rows = self.rows(60, (110.0, 60), (106.0, 40), (104.0, 33), (90.0, 0))
        card, mine, _ = card_and_oracle(rows)
        engine = card["numbers"]["body_fat_pct"]
        self.assertAlmostEqual(engine, mine, places=6)
        lean = 110.0 * (1 - oracle.body_fat(self.rows(0, (110.0, 0)), dt.date.fromisoformat(TODAY))[0] / 100)
        self.assertAlmostEqual(engine, 100 * (104.0 - lean) / 104.0, places=6)


if __name__ == "__main__":
    unittest.main()
