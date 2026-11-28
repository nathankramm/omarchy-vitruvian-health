"""Who is cut, who holds, and who is lean (round 29, superseding round 28's cut rule). A cut only when the weight is
over its ideal and the waist over its own; under the ideal weight, whatever the waist, the plan builds muscle at a
steady weight. "Lean" is said only of a waist at or under its ideal or an adult's BMI under 18.5. No intake range
goes under the person's own resting energy."""

import json
import math
import os
import re
import shutil
import tempfile
import unittest

import helpers
import oracle_vitruvian as oracle
from helpers import entry
from test_coach import HOME_GYM, profile_save, read, valid_plan
from vitruvian import brief as brief_mod
from vitruvian import plan

TODAY = "2026-10-30"
# "lean" as a word about the person; "lean mass" is a quantity, not a judgment
CALLED_LEAN = re.compile(r"\blean\b(?! mass)", re.IGNORECASE)


def home_at(height_cm, weight_kg, waist_cm, bf=None, born=1990, days=None):
    home = helpers.new_home()
    rows = [entry("height", height_cm, "2026-10-01", "onboarding"), entry("waist", waist_cm, "2026-10-29")]
    rows += [entry("weight", weight_kg, d, "quick") for d in ("2026-10-28", "2026-10-29", "2026-10-30")]
    if bf is not None:
        rows.append(entry("body_fat_pct", bf, "2026-10-29", "document"))
    helpers.write_index(home, rows)
    out, code = helpers.run(home, "details-save", f'{{"birth_year": "{born}"}}', today=TODAY)
    assert code == 0, out
    setup = dict(HOME_GYM, days_per_week=days) if days is not None else HOME_GYM
    out, code = profile_save(home, setup, birth_year=None)
    assert code == 0, out
    return home


def brief_of(home, today=TODAY):
    out, code = helpers.run(home, "plan-brief", today=today)
    assert code == 0, out
    return read(home, "plan-brief.json")


def the_sample():
    home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
    shutil.copytree(os.path.join(helpers.FIXTURES, "sample"), home)
    return home


def resting(b):
    """Katch–McArdle from the brief's own lean mass, in kg."""
    lean = float(b["gaps"]["lean_mass"].split()[0])
    lean_kg = lean if b["gaps"]["lean_mass"].endswith("kg") else lean * 0.45359237
    return 370 + 21.6 * lean_kg


def hold_plan(b, food):
    return valid_plan(b, food=food, summary="Keep what you have and get stronger.")


def about_food(reasons):
    return [r for r in reasons if "food" in r or "kcal" in r or "calorie" in r]


def words_about_him(b):
    """Every string the brief says, its keys included: what an agent reads about the person."""
    return json.dumps(b, ensure_ascii=False)


class NotCalledLean:
    """A man under his ideal weight with his waist over its ideal holds his weight and is never called lean."""

    b: dict

    def test_he_holds(self):
        self.assertEqual((self.b["priority"], self.b["hold"]), ("hold", brief_mod.UNDER_WEIGHT_LINE))

    def test_his_brief_never_calls_him_lean(self):
        self.assertNotIn("lean", self.b)
        self.assertIsNone(CALLED_LEAN.search(words_about_him(self.b)), CALLED_LEAN.search(words_about_him(self.b)))

    def test_his_intake_is_his_energy_range(self):
        n = self.b["nutrition"]
        if n["intake_kcal_per_day"] is None:
            self.skipTest("no training days saved")
        self.assertEqual(n["intake_kcal_per_day"]["text"], n["energy_kcal_per_day"]["text"])

    def test_steady_with_no_figure_passes(self):
        row = self.b["nutrition"]["protein_g_per_day"]["per_meal"][1]["text"]
        got = plan.check(hold_plan(self.b, f"Protein {row}. Eat about what holds your weight steady."), self.b)
        self.assertEqual(about_food(got), [])

    def test_a_deficit_is_refused_and_no_reason_calls_him_lean(self):
        row = self.b["nutrition"]["protein_g_per_day"]["per_meal"][1]["text"]
        got = plan.check(hold_plan(self.b, f"Protein {row}. Eat a little under your daily energy use."), self.b)
        self.assertTrue(any('must not say "under"' in r for r in got), got)
        self.assertFalse([r for r in got if CALLED_LEAN.search(r)], got)


class TheThinManTest(NotCalledLean, unittest.TestCase):
    """Round 24's thin man: 170 cm, 53.5 kg (BMI 18.51), an 80 cm waist, 4.4 cm over its 75.7 cm ideal. Under his
    69.4 kg ideal weight, so he holds it and builds muscle, and he is not lean by either line."""

    @classmethod
    def setUpClass(cls):
        cls.b = brief_of(home_at(170.0, 53.5, 80.0))

    def test_he_is_over_both_lean_lines(self):
        self.assertGreater(53.5 / 1.70**2, 18.5)
        self.assertGreater(80.0, 0.445 * 170)

    def test_1250_kcal_is_refused(self):
        row = self.b["nutrition"]["protein_g_per_day"]["per_meal"][1]["text"]
        food = f"Protein {row}. Eat about what holds your weight steady, about 1,250 kcal a day."
        got = plan.check(hold_plan(self.b, food), self.b)
        self.assertTrue(any("is outside your intake range" in r for r in got), got)


class TheSampleTest(NotCalledLean, unittest.TestCase):
    """200.6 lb against a 206.9 lb ideal, a 36.3 in waist against 32.9 in: short of muscle and over at the waist."""

    @classmethod
    def setUpClass(cls):
        home = the_sample()
        out, code = helpers.run(home, "plan-brief")
        assert code == 0, out
        cls.b = read(home, "plan-brief.json")

    def test_the_numbers_are_the_samples(self):
        self.assertEqual((self.b["weight"]["you"], self.b["weight"]["ideal"]), ("200.6 lb", "206.9 lb"))
        waist = self.b["sites"][0]
        self.assertEqual((waist["you"], waist["ideal"]), ("36.3 in", "32.9 in"))


class WhoIsCutTest(unittest.TestCase):
    """A cut only over both lines; lean only at the waist's ideal or an adult BMI under 18.5."""

    def test_over_the_ideal_weight_and_the_ideal_waist_is_cut(self):
        b = brief_of(home_at(180.0, 95.0, 0.445 * 180 + 8, bf=22.0))
        self.assertEqual((b["priority"], b["hold"]), ("waist", ""))
        self.assertGreaterEqual(b["nutrition"]["intake_kcal_per_day"]["low"], resting(b))

    def test_under_the_ideal_weight_with_the_waist_over_holds(self):
        """180 cm: the ideal weight is 22 × 1.8² ÷ 0.865 = 82.4 kg; 82 kg with a waist 8 cm over and 20% measured."""
        b = brief_of(home_at(180.0, 82.0, 0.445 * 180 + 8, bf=20.0))
        self.assertEqual((b["priority"], b["hold"]), ("hold", brief_mod.UNDER_WEIGHT_LINE))

    def test_at_the_ideal_waist_and_under_the_ideal_weight_holds_and_is_lean(self):
        b = brief_of(home_at(180.0, 75.0, 0.445 * 180, bf=12.0))
        self.assertEqual((b["priority"], b["hold"]), ("hold", brief_mod.LEAN_LINE))

    def test_over_the_ideal_weight_at_the_ideal_waist_holds_and_is_lean(self):
        b = brief_of(home_at(180.0, 90.0, 0.445 * 180, bf=12.0))
        self.assertEqual((b["priority"], b["hold"]), ("hold", brief_mod.LEAN_LINE))

    def test_a_bmi_of_18_holds_and_is_lean(self):
        b = brief_of(home_at(180.0, 18.0 * 1.8**2, 0.445 * 180 + 6, bf=18.0))
        self.assertEqual((b["priority"], b["hold"]), ("hold", brief_mod.LEAN_BMI_LINE))

    def test_an_adults_bmi_under_18_5_is_lean_whatever_the_ideal(self):
        """Under about 131 cm the ideal's own BMI drops under 18.5: at 130 cm, 31.2 kg is over the ideal's
        31.04 kg and still a BMI of 18.46."""
        b = brief_of(home_at(130.0, 31.2, 0.445 * 130 + 6, bf=24.0))
        self.assertLess(31.2 / 1.30**2, 18.5)
        self.assertGreater(31.2, 22.0 * 1.8**2 * (130 / 180) ** 3 / 0.865)
        self.assertEqual((b["priority"], b["hold"]), ("hold", brief_mod.LEAN_BMI_LINE))

    def test_the_lean_lines_name_the_waist_and_the_bmi_only(self):
        self.assertIsNone(CALLED_LEAN.search(brief_mod.UNDER_WEIGHT_LINE))
        self.assertIn("weight", brief_mod.UNDER_WEIGHT_LINE)
        self.assertIn("muscle", brief_mod.UNDER_WEIGHT_LINE)

    def test_his_own_lean_mass_sets_his_ideal_weight(self):
        """180 cm, 80 kg lean (the ideal's 71.3), 13% measured: 91.95 kg is over the ideal's 82.4 kg and under his own
        80 ÷ 0.865 = 92.5 kg (D184), so even with his waist 8 cm over its ideal he holds."""
        b = brief_of(home_at(180.0, 80.0 / 0.87, 0.445 * 180 + 8, bf=13.0))
        self.assertEqual((b["priority"], b["hold"]), ("hold", brief_mod.UNDER_WEIGHT_LINE))

    def test_no_weight_no_line(self):
        home = helpers.new_home()
        helpers.write_index(home, [entry("height", 180.0, "2026-10-01", "onboarding")])
        out, code = helpers.run(home, "details-save", '{"birth_year": "1990"}', today=TODAY)
        self.assertEqual(code, 0, out)
        self.assertEqual(brief_of(home)["hold"], "")


class TheRestingFloorTest(unittest.TestCase):
    """150 cm, 60 kg, 30% measured: lean 42 kg, resting 1,277 kcal; 500 under the midpoint is 1,256."""

    WEIGHT = 60.0

    @classmethod
    def setUpClass(cls):
        cls.b = brief_of(home_at(150.0, cls.WEIGHT, 0.445 * 150 + 10, bf=30.0, days=3))

    def test_the_cut_never_goes_under_resting_energy(self):
        intake = self.b["nutrition"]["intake_kcal_per_day"]
        self.assertEqual(self.b["priority"], "waist")
        rest = resting(self.b)
        self.assertLess(oracle.to50(rest * 1.375 - 500), rest)
        self.assertGreaterEqual(intake["low"], rest)
        self.assertEqual(intake["low"], math.ceil(rest / 50) * 50)

    def test_the_oracle_agrees(self):
        intake = self.b["nutrition"]["intake_kcal_per_day"]
        lean_kg = self.WEIGHT * 0.70
        self.assertEqual((intake["low"], intake["high"]), oracle.intake_range(lean_kg, 3, cutting=True))

    def test_the_basis_says_so(self):
        self.assertIn("never under your resting energy", self.b["nutrition"]["intake_kcal_per_day"]["basis"])


class TheFloorRoundsUpTest(TheRestingFloorTest):
    """58.6 kg: lean 41.0 kg, resting 1,256 kcal, which rounds to 1,250, under it; the floor is 1,300."""

    WEIGHT = 58.6


if __name__ == "__main__":
    unittest.main()
