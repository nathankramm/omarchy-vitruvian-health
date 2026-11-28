"""A scan's lean mass stays where the scan put it (round 33, M18; as D221 does for the tape estimate). A DEXA's body
fat was applied to today's weight for its 28 days, so 4 kg lost after the scan read as lean mass lost and the numbers
jumped on day 29. The scan pairs with its own week's weight (D304's pairing) and the weight since then moves only the
fat; with no weigh-in that near, the scan's own percentage stands. The oracle reckons it the same way. Every value is
synthetic."""

import datetime as dt
import unittest

import helpers
import oracle_vitruvian as oracle
from helpers import entry

TODAY = "2026-11-15"


def card_and_oracle(rows):
    home = helpers.new_home()
    helpers.write_index(home, rows)
    card, _ = helpers.run(home, "card", today=TODAY)
    pct, kind = oracle.body_fat(rows, dt.date.fromisoformat(TODAY))
    return card["numbers"]["body_fat_pct"], pct, kind


def scan(day, pct):
    e = entry("body_fat_pct", pct, day, "document")
    e["doc"] = {"name": "dexa-scan.pdf", "sha256": "a" * 64}
    return e


class ScanLeanTest(unittest.TestCase):
    def test_weight_lost_since_the_scan_is_fat(self):
        rows = [entry("height", 180.0, "2026-01-01", "onboarding"), scan("2026-11-05", 20.0)]
        rows += [entry("weight", 90.0, "2026-11-05", "quick"), entry("weight", 86.0, "2026-11-15", "quick")]
        engine, mine, kind = card_and_oracle(rows)
        self.assertEqual(kind, "measured")
        self.assertAlmostEqual(engine, 100 * (86.0 - 72.0) / 86.0, places=6)
        self.assertAlmostEqual(engine, mine, places=6)

    def test_with_no_weigh_in_near_the_scan_its_figure_stands(self):
        rows = [entry("height", 180.0, "2026-01-01", "onboarding"), scan("2026-11-05", 20.0)]
        rows += [entry("weight", 86.0, "2026-11-15", "quick")]
        engine, mine, _ = card_and_oracle(rows)
        self.assertAlmostEqual(engine, 20.0, places=6)
        self.assertAlmostEqual(mine, 20.0, places=6)


class OutOfBoundsTest(unittest.TestCase):
    """Round 35, A-9: a scan, then someone else's 60 kg from a shared scale, read "-6.7%" as measured. A move that
    leaves the metric's own bounds (2–60%) came from a weigh-in that can't be his: the scan's figure stands."""

    def rows(self, kg_today):
        rows = [entry("height", 180.0, "2026-01-01", "onboarding"), scan("2026-11-05", 20.0)]
        rows.append(entry("weight", 80.0, "2026-11-05", "quick"))
        return rows + [entry("weight", kg_today, "2026-11-15", "apple_health")]

    def test_a_negative_figure_is_never_shown(self):
        engine, mine, kind = card_and_oracle(self.rows(60.0))
        self.assertEqual(kind, "measured")
        self.assertAlmostEqual(engine, 20.0, places=6)
        self.assertAlmostEqual(mine, 20.0, places=6)

    def test_a_move_inside_the_bounds_still_moves(self):
        engine, mine, _ = card_and_oracle(self.rows(95.0))
        self.assertAlmostEqual(engine, 100 * (95.0 - 64.0) / 95.0, places=6)
        self.assertAlmostEqual(engine, mine, places=6)


class SinceTest(unittest.TestCase):
    """Round 35, A-10: "and your weight since" was said where the only weigh-in was the scan day's, since an exact float
    compare after a round trip differed in its last bit. It is said only where the figure shown moved."""

    def note(self, kg, pct, later=None):
        rows = [entry("height", 180.0, "2026-01-01", "onboarding"), scan("2026-11-12", pct)]
        rows.append(entry("weight", kg, "2026-11-12", "quick"))
        if later is not None:
            rows.append(entry("weight", later, "2026-11-15", "quick"))
        home = helpers.new_home()
        helpers.write_index(home, rows)
        card, _ = helpers.run(home, "card", today=TODAY)
        return card["body"]["headline_source"]

    def test_the_scan_day_s_weight_alone(self):
        for kg, pct in ((97.34, 19.0), (80.0, 20.0), (83.17, 23.3), (101.9, 27.1)):
            with self.subTest(kg=kg, pct=pct):
                self.assertNotIn("weight since", self.note(kg, pct))

    def test_a_weight_since_that_moves_it(self):
        self.assertIn("weight since", self.note(90.0, 20.0, later=86.0))


if __name__ == "__main__":
    unittest.main()
