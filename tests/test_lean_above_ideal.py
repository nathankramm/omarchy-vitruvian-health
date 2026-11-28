"""Muscle above the ideal stays (D184): the fat target is 13.5% of this body, so a man at 13.5% has no
fat to lose however much lean he carries. Nobody at or below the ideal lean moves by a gram."""

import datetime as dt
import json
import os
import unittest

import helpers
import oracle_vitruvian as oracle
from helpers import entry

TODAY = "2026-10-30"
H180 = 180.0
LEAN = 80.0
IDEAL_LEAN = 22.0 * 1.8**2


def at(lean_kg, bf_pct, height=H180):
    """A folder with this lean mass and a fresh measured body fat, three weigh-ins this week."""
    kg = lean_kg / (1 - bf_pct / 100)
    home = helpers.new_home()
    days = ("2026-10-28", "2026-10-29", "2026-10-30")
    rows = [entry("height", height, "2026-10-01", "onboarding"), entry("waist", 0.445 * height, "2026-10-29")]
    rows += [entry("weight", kg, d, "quick") for d in days]
    rows.append(entry("body_fat_pct", bf_pct, "2026-10-29", "document"))
    helpers.write_index(home, rows)
    return home


def card(home):
    return helpers.run(home, "card", today=TODAY)[0]


def headline(c):
    return {r["id"]: r["value"] for r in c["body"]["headline"]}


def brief(home):
    helpers.run(home, "plan-brief", today=TODAY)
    with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
        return json.load(f)


def ideal_fat(n):
    return n["ideal"]["lean_kg"] * 13.5 / (100.0 - 13.5)


class WorkedExampleTest(unittest.TestCase):
    """1.80 m, 80 kg lean, exactly 13.5%: today's rule says 1.36 kg to lose, which would be 12.2%."""

    @classmethod
    def setUpClass(cls):
        cls.home = at(LEAN, 13.5)
        cls.card = card(cls.home)
        cls.n = cls.card["numbers"]

    def test_the_old_rule_said_1_36_kg(self):
        old = self.n["fat_kg"] - IDEAL_LEAN * 13.5 / 86.5
        self.assertAlmostEqual(old, 1.36, places=2)

    def test_fat_to_lose_is_none(self):
        self.assertAlmostEqual(self.n["fat_to_lose_kg"], 0, places=9)
        self.assertEqual(headline(self.card)["fat"], "none")

    def test_muscle_to_build_stays_none(self):
        self.assertLess(self.n["lean_to_gain_kg"], 0)
        self.assertEqual(headline(self.card)["lean"], "none")

    def test_the_weight_ideal_is_this_body_at_13_5(self):
        self.assertAlmostEqual(self.n["weight_ideal_kg"], LEAN / 0.865, places=9)
        row = self.card["body"]["weight"]
        self.assertEqual(row["ideal"], row["you"])

    def test_the_hover_reads_the_same_weight(self):
        rows = {r["label"]: r for r in self.card["quick"]["rows"]}
        self.assertEqual(rows["Weight"]["ideal"], self.card["body"]["weight"]["ideal"])

    def test_the_check_in_reads_the_same_weight(self):
        sites = {s["id"]: s for s in self.card["checkin"]["sites"]}
        self.assertEqual(sites["weight"]["ideal"], self.card["body"]["weight"]["ideal"])

    def test_the_brief_reads_the_same(self):
        b = brief(self.home)
        self.assertEqual(b["gaps"]["fat_to_lose"], "none")
        self.assertEqual(b["gaps"]["muscle_to_build"], "none")
        self.assertEqual(b["weight"]["ideal"], self.card["body"]["weight"]["ideal"])
        self.assertNotIn("fat_to_lose", [r["id"] for r in b["to_account"]])

    def test_definitions_say_whose_lean_mass(self):
        rows = [r for g in self.card["reference"]["groups"] for r in g["rows"]]
        weight = next(r for r in rows if r["id"] == "weight")
        self.assertIn(self.card["body"]["weight"]["ideal"], weight["ideal"])
        self.assertIn("your lean mass ÷ 0.865", weight["ideal"])

    def test_the_anchors_do_not_move(self):
        i = self.n["ideal"]
        self.assertAlmostEqual(i["lean_kg"], IDEAL_LEAN, places=9)
        self.assertAlmostEqual(i["weight_kg"], IDEAL_LEAN / 0.865, places=9)
        self.assertAlmostEqual(i["fat_kg"], IDEAL_LEAN * 13.5 / 86.5, places=9)
        self.assertEqual(self.card["body"]["body_fat"]["ideal"], "13.5%")

    def test_protein_stays_on_the_ideal_weight_for_the_height(self):
        p = brief(self.home)["nutrition"]["protein_g_per_day"]
        self.assertEqual((p["low"], p["high"]), oracle.protein_range(IDEAL_LEAN / 0.865))


class AboveIdealWithFatTest(unittest.TestCase):
    def test_the_target_lands_at_exactly_13_5(self):
        n = card(at(LEAN, 20.0))["numbers"]
        left = n["weight_kg"] - n["fat_to_lose_kg"]
        self.assertAlmostEqual(n["fat_to_lose_kg"], 100.0 - LEAN / 0.865, places=6)
        self.assertAlmostEqual((left - LEAN) / left * 100, 13.5, places=6)

    def test_a_gap_that_rounds_to_zero_is_none(self):
        c = card(at(LEAN, 13.5001))
        self.assertGreater(c["numbers"]["fat_to_lose_kg"], 0)
        self.assertEqual(headline(c)["fat"], "none")

    def test_under_13_5_there_is_none(self):
        c = card(at(LEAN, 11.0))
        self.assertLess(c["numbers"]["fat_to_lose_kg"], 0)
        self.assertEqual(headline(c)["fat"], "none")

    def test_the_oracle_agrees(self):
        for lean, bf in ((LEAN, 13.5), (LEAN, 20.0), (IDEAL_LEAN + 0.5, 16.0), (95.0, 25.0)):
            home = at(lean, bf)
            n = card(home)["numbers"]
            want = oracle.expected(home, dt.date.fromisoformat(TODAY))
            for key in ("fat_to_lose_kg", "lean_to_gain_kg", "weight_ideal_kg"):
                with self.subTest(lean=lean, bf=bf, key=key):
                    self.assertTrue(oracle.close(n[key], want[key]), f"{n[key]} != {want[key]}")


class AtOrBelowIdealTest(unittest.TestCase):
    """Exactly today's numbers: the rule reads only a lean mass above the ideal."""

    def test_nothing_moves(self):
        for lean, bf in ((IDEAL_LEAN, 13.5), (IDEAL_LEAN, 25.0), (60.0, 13.5), (60.0, 30.0), (IDEAL_LEAN - 0.01, 20.0)):
            n = card(at(lean, bf))["numbers"]
            with self.subTest(lean=lean, bf=bf):
                self.assertEqual(n["fat_to_lose_kg"], n["fat_kg"] - ideal_fat(n))
                self.assertEqual(n["weight_ideal_kg"], n["ideal"]["weight_kg"])

    def test_definitions_keep_their_words(self):
        c = card(at(60.0, 20.0))
        rows = [r for g in c["reference"]["groups"] for r in g["rows"]]
        weight = next(r for r in rows if r["id"] == "weight")
        self.assertIn("ideal lean mass ÷ 0.865", weight["ideal"])


if __name__ == "__main__":
    unittest.main()
