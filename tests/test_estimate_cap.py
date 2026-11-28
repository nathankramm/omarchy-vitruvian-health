"""A heavy man's ideal weight isn't inflated (round 25, review #10): with body fat estimated from the tape, counted
lean mass stops at a fat-free mass index of 25 normalized to 1.80 m (Kouri 1995: FFM/h² + 6.3 × (1.80 − h)), which
men rarely pass without drugs. Before, 5′10″, 350 lb and a 50 in waist read an ideal of 281.1 lb (an FFMI near 35)."""

import unittest

import helpers
import oracle_vitruvian as oracle
from helpers import entry

LB = 0.45359237
H_M = 70 * 2.54 / 100


def cap_lean(h_m):
    return (25 - 6.3 * (1.80 - h_m)) * h_m**2


def home_at(weight_lb, waist_in, bf=None):
    rows = [entry("height", H_M * 100, "2026-10-01", "onboarding"), entry("waist", waist_in * 2.54, "2026-10-29")]
    rows += [entry("weight", weight_lb * LB, d, "quick") for d in ("2026-10-28", "2026-10-29", "2026-10-30")]
    if bf is not None:
        rows.append(entry("body_fat_pct", bf, "2026-10-29", "document"))
    home = helpers.new_home()
    helpers.write_index(home, rows)
    return home, rows


def numbers(home):
    card, _ = helpers.run(home, "--units", "us", "card")
    return card["numbers"], card["body"]


class TheCapTest(unittest.TestCase):
    def test_the_reviews_man(self):
        home, _ = home_at(350, 50)
        n, body = numbers(home)
        kg = 350 * LB
        want = 100 * (kg - cap_lean(H_M)) / kg
        self.assertAlmostEqual(n["body_fat_pct"], want, places=6)
        self.assertEqual(body["weight"]["ideal"].split()[0], f"{cap_lean(H_M) / 0.865 / LB:.1f}")

    def test_the_oracle_agrees(self):
        home, rows = home_at(350, 50)
        n, _ = numbers(home)
        pct, kind = oracle.body_fat(rows, oracle.day("2026-10-30"))
        self.assertEqual(kind, "estimate")
        self.assertAlmostEqual(n["body_fat_pct"], pct, places=6)

    def test_an_ordinary_man_is_not_capped(self):
        home, _ = home_at(200, 40)
        n, _ = numbers(home)
        direct = -26.97 - 0.12 * 200 + 1.99 * 40
        self.assertAlmostEqual(n["body_fat_pct"], direct, places=6)

    def test_a_scan_is_never_capped(self):
        """A DEXA scan measures the lean mass: 230 lb at 12% is an FFMI near 29, and stays so."""
        home, _ = home_at(230, 34, bf=12.0)
        n, _ = numbers(home)
        self.assertAlmostEqual(n["body_fat_pct"], 12.0, places=6)


if __name__ == "__main__":
    unittest.main()
