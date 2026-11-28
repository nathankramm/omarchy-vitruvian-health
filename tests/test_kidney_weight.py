"""The kidney cap is 0.8 g per kg of body weight (KDIGO 2024, D163), counted on the ideal weight for the height; a man
lighter than his ideal weight got more than 0.8 g per kg of his own (round 30, A-8: about 1.1 g/kg). The cap is now
counted on the lower of his weight and the ideal: the engine's own two figures, no new number. Every value is
synthetic."""

import json
import unittest

import helpers
import oracle_vitruvian as oracle
from test_coach import egfr, valid_plan
from test_lean import brief_of, home_at
from vitruvian import plan

STEADY = "Eat about what holds your weight steady."


def kidney_home(weight_kg):
    home = home_at(180.0, weight_kg, 84.0)
    with open(f"{home}/index.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(egfr(55, 3), sort_keys=True) + "\n")
    return home


def ideal_kg(home):
    return helpers.run(home, "card")[0]["numbers"]["ideal"]["weight_kg"]


class LightManTest(unittest.TestCase):
    def test_a_light_mans_cap_is_on_his_own_weight(self):
        home = kidney_home(58.0)
        p = brief_of(home)["nutrition"]["protein_g_per_day"]
        cap = oracle.kidney_protein(ideal_kg(home), 58.0)
        self.assertLess(cap, oracle.kidney_protein(ideal_kg(home)))
        self.assertEqual((p["low"], p["high"], p["text"]), (cap, cap, f"{cap} g a day"))
        self.assertTrue(p["basis"].startswith("0.36 g per lb of your weight ("), p["basis"])
        self.assertIn("KDIGO 2024", p["basis"])

    def test_a_heavier_mans_cap_stays_on_the_ideal(self):
        home = kidney_home(100.0)
        p = brief_of(home)["nutrition"]["protein_g_per_day"]
        cap = oracle.kidney_protein(ideal_kg(home), 100.0)
        self.assertEqual(cap, oracle.kidney_protein(ideal_kg(home)))
        self.assertEqual(p["high"], cap)
        self.assertIn("of the ideal weight for your height", p["basis"])

    def test_plan_check_holds_the_lower_cap(self):
        home = kidney_home(58.0)
        b = brief_of(home)
        cap = b["nutrition"]["protein_g_per_day"]["high"]
        above = oracle.kidney_protein(ideal_kg(home))
        food = f"Protein {above} g a day. {STEADY}"
        got = plan.check(valid_plan(b, food=food), b)
        self.assertTrue(any("protein" in r.lower() for r in got), got)
        got = plan.check(valid_plan(b, food=f"Protein {cap} g a day. {STEADY}"), b)
        self.assertFalse([r for r in got if "protein" in r.lower()], got)


if __name__ == "__main__":
    unittest.main()
