"""Weight lost between tapes isn't muscle lost (round 25, review #9): the tape estimate pairs the waist with its own
day's weight, so lean mass stays where that pair put it and a later weigh-in moves only the fat. Before, 5′10″, 200 lb
and a 40 in waist read 9 lb of muscle to build, and six pounds lost with no new tape read 14."""

import datetime as dt
import unittest

import helpers
import oracle_vitruvian as oracle
from helpers import entry

LB = 0.45359237
START = dt.date(2026, 10, 1)


def day(n):
    return (START + dt.timedelta(days=n)).isoformat()


def home_losing(lb_a_day, days, waist_in=40.0, later_waist=None):
    rows = [entry("height", 70 * 2.54, day(0), "onboarding"), entry("waist", waist_in * 2.54, day(0))]
    rows += [entry("weight", (200 - lb_a_day * n) * LB, day(n), "quick") for n in range(days + 1)]
    if later_waist is not None:
        rows.append(entry("waist", later_waist * 2.54, day(days)))
    home = helpers.new_home()
    helpers.write_index(home, rows)
    return home, rows


def headline(home, today):
    card, _ = helpers.run(home, "--units", "us", "card", today=today)
    return {h["id"]: h["value"] for h in card["body"]["headline"]}


def lb(text):
    return float(text.split()[1])


class PairedTest(unittest.TestCase):
    def test_day_zero(self):
        home, _ = home_losing(0.6, 0)
        self.assertEqual(headline(home, day(0))["lean"], "about 9 lb")

    def test_six_pounds_lost_with_no_new_tape_is_fat(self):
        home, _ = home_losing(0.6, 13)
        then, now = headline(home, day(0)), headline(home, day(13))
        self.assertEqual(now["lean"], then["lean"])
        self.assertLess(lb(now["fat"]), lb(then["fat"]))

    def test_the_oracle_agrees(self):
        home, rows = home_losing(0.6, 13)
        card, _ = helpers.run(home, "card", today=day(13))
        pct, kind = oracle.body_fat(rows, dt.date.fromisoformat(day(13)))
        self.assertEqual(kind, "estimate")
        self.assertAlmostEqual(card["numbers"]["body_fat_pct"], pct, places=6)

    def test_a_new_tape_pairs_with_its_own_day(self):
        """A 39 in waist on day 13 pairs with day 13's weight, not day 0's."""
        home, rows = home_losing(0.6, 13, later_waist=39.0)
        card, _ = helpers.run(home, "card", today=day(13))
        w = sum(r["value"] for r in rows if r["metric"] == "weight" and r["date"] >= day(7)) / 7
        direct = -26.97 - 0.12 * (w / LB) + 1.99 * 39.0
        self.assertAlmostEqual(card["numbers"]["body_fat_pct"], direct, places=6)


class NearTheWaistTest(unittest.TestCase):
    """A weigh-in pairs with a waist only within the week around the waist's day (round 33, H5). At 180 cm, a waist of
    83 cm on Nov 13 and 93 kg on Nov 14 read 13%; adding only a 2024 weigh-in of 80 kg read 29%, "Fat to lose about 15
    kg", ideal 82.4 kg and a cut, since the waist paired with the last weigh-in on or before its day, of any age."""

    WAIST_DAY = "2026-11-13"

    def card(self, weights, today="2026-11-15"):
        rows = [entry("height", 180.0, "2026-01-01", "onboarding"), entry("waist", 83.0, self.WAIST_DAY)]
        rows += [entry("weight", kg, when, "quick") for when, kg in weights]
        home = helpers.new_home()
        helpers.write_index(home, rows)
        card, _ = helpers.run(home, "card", today=today)
        pct, _ = oracle.body_fat(rows, dt.date.fromisoformat(today))
        return card, pct

    def test_an_old_weigh_in_never_sets_the_lean_mass(self):
        without, _ = self.card([("2026-11-14", 93.0)])
        withold, pct = self.card([("2024-11-01", 80.0), ("2026-11-14", 93.0)])
        self.assertAlmostEqual(withold["numbers"]["body_fat_pct"], without["numbers"]["body_fat_pct"], places=6)
        self.assertAlmostEqual(withold["numbers"]["body_fat_pct"], pct, places=6)
        self.assertLess(withold["numbers"]["body_fat_pct"], 15)

    def test_the_nearest_within_the_week_pairs(self):
        card, pct = self.card([("2026-11-10", 95.0), ("2026-11-14", 93.0)])
        tape = 93.0
        lean = tape * (1 - oracle_army(tape, 83.0) / 100)
        self.assertAlmostEqual(card["numbers"]["body_fat_pct"], 100 * (93.0 - lean) / 93.0, places=6)
        self.assertAlmostEqual(card["numbers"]["body_fat_pct"], pct, places=6)

    def test_with_none_near_today_s_weight_stands_alone(self):
        card, pct = self.card([("2026-09-01", 80.0), ("2026-11-21", 93.0)], today="2026-11-22")
        self.assertAlmostEqual(card["numbers"]["body_fat_pct"], oracle_army(93.0, 83.0), places=6)
        self.assertAlmostEqual(card["numbers"]["body_fat_pct"], pct, places=6)


def oracle_army(kg, waist_cm):
    return -26.97 - 0.12 * (kg / LB) + 1.99 * (waist_cm / 2.54)


if __name__ == "__main__":
    unittest.main()
