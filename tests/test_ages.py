"""Built for adults, open from 16 (round 25, review #2; the owner's decision of 2026-11-11 21:35). Under 16 is
refused in onboarding and Your details. At 16 and 17 the engine holds a plan to no deficit, no calorie figure and
no fat-loss priority; adult BMI rules don't apply; and Body and onboarding say the ideal is a grown adult's."""

import json
import os
import unittest

import helpers
from helpers import entry
from test_coach import HOME_GYM, profile_save, read, valid_plan
from vitruvian import brief as brief_mod
from vitruvian import card as card_mod
from vitruvian import plan

TODAY = "2026-10-30"
H = 180.0
WAIST_OVER = 0.445 * H + 8


def save_year(home, year):
    return helpers.run(home, "details-save", f'{{"birth_year": "{year}"}}', today=TODAY)


def teen(born, weight_kg=95.0, waist_cm=WAIST_OVER, bf=22.0):
    home = helpers.new_home()
    rows = [entry("height", H, "2026-10-01", "onboarding"), entry("waist", waist_cm, "2026-10-29")]
    rows += [entry("weight", weight_kg, d, "quick") for d in ("2026-10-28", "2026-10-29", "2026-10-30")]
    rows.append(entry("body_fat_pct", bf, "2026-10-29", "document"))
    helpers.write_index(home, rows)
    out, code = save_year(home, born)
    assert code == 0, out
    out, code = profile_save(home, HOME_GYM, birth_year=None)
    assert code == 0, out
    return home


def brief_of(home):
    out, code = helpers.run(home, "plan-brief", today=TODAY)
    assert code == 0, out
    return read(home, "plan-brief.json")


def card_of(home):
    out, code = helpers.run(home, "card", today=TODAY)
    assert code == 0, out
    return out


class UnderSixteenTest(unittest.TestCase):
    def test_a_15_year_old_is_refused(self):
        home = helpers.new_home()
        out, code = save_year(home, 2011)
        self.assertNotEqual(code, 0)
        self.assertEqual(out["reasons"], ["Vitruvian is for ages 16 and up."])

    def test_16_is_taken(self):
        home = helpers.new_home()
        out, code = save_year(home, 2009)
        self.assertEqual(code, 0, out)

    def test_this_years_baby_is_refused_too(self):
        out, _ = save_year(helpers.new_home(), 2026)
        self.assertEqual(out["reasons"], ["Vitruvian is for ages 16 and up."])

    def test_a_year_saved_before_stops_make_a_plan(self):
        home = teen(2009)
        with open(os.path.join(home, "details.json"), "w", encoding="utf-8") as f:
            json.dump({"format": 1, "birth_year": 2012, "saved_at": "2026-10-01T09:00:00-05:00"}, f)
        out, code = helpers.run(home, "coach", today=TODAY)
        self.assertNotEqual(code, 0)
        self.assertIn("Vitruvian is for ages 16 and up.", out.get("error", ""))


class SixteenAndSeventeenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # the youngest the year allows (round 28, review #8): born 2009 is 16 on Oct 30, 2026, at the youngest
        cls.b16 = brief_of(teen(2009))
        cls.b17 = brief_of(teen(2008))
        cls.b18 = brief_of(teen(2007))
        cls.row = cls.b17["nutrition"]["protein_g_per_day"]["per_meal"][1]["text"]

    def test_the_priority_is_growing_at_16_and_17_only(self):
        self.assertEqual(self.b16["priority"], "growing")
        self.assertEqual(self.b17["priority"], "growing")
        self.assertEqual(self.b18["priority"], "waist")

    def test_no_calorie_figure_reaches_the_brief(self):
        for b in (self.b16, self.b17):
            self.assertIsNone(b["nutrition"]["energy_kcal_per_day"])
            self.assertIsNone(b["nutrition"]["intake_kcal_per_day"])
            self.assertEqual(b["nutrition"]["growing"], brief_mod.GROWING_FOOD)
        self.assertIsNotNone(self.b18["nutrition"]["intake_kcal_per_day"])
        self.assertEqual(self.b18["nutrition"]["growing"], "")

    def test_protein_guidance_stays(self):
        self.assertTrue(self.b17["nutrition"]["protein_g_per_day"]["per_meal"])

    def test_adult_lean_rules_dont_apply(self):
        b = brief_of(teen(2008, weight_kg=60.0, waist_cm=0.445 * H + 2, bf=12.0))
        self.assertEqual((b["priority"], b["hold"]), ("growing", ""))

    def growing_plan(self, food, **over):
        b = self.b17
        p = valid_plan(b, food=food, focus=["hold"], summary="Build strength and fitness: lift on your training days.")
        p.update(over)
        return plan.check(p, b)

    def test_eat_enough_to_recover_and_grow_passes(self):
        self.assertEqual(self.growing_plan(f"Protein {self.row}. Eat enough to recover and grow."), [])

    def test_a_cut_is_refused(self):
        got = self.growing_plan(f"Protein {self.row}. Eat a little under your daily energy use.")
        self.assertTrue(any("at 16 and 17 a plan never cuts" in r for r in got), got)

    def test_a_calorie_figure_is_refused(self):
        got = self.growing_plan(f"Protein {self.row}. Eat enough to recover and grow, about 2,800 kcal a day.")
        self.assertTrue(any("at 16 and 17 a plan names no calorie figure" in r for r in got), got)

    def test_holding_the_weight_steady_is_refused(self):
        got = self.growing_plan(f"Protein {self.row}. Eat about what holds the weight steady.")
        self.assertTrue(any("food must say to eat enough to recover and grow" in r for r in got), got)

    def test_fat_loss_talk_is_refused(self):
        got = self.growing_plan(
            f"Protein {self.row}. Eat enough to recover and grow.",
            summary="Lose fat while building muscle: lift on your training days.",
        )
        self.assertTrue(any("at 16 and 17 the plan is strength and fitness, never fat loss" in r for r in got), got)

    def test_each_fat_loss_phrase_is_refused(self):
        for line in (
            "Keep a small deficit and lift on your training days.",
            "Lose weight slowly while you lift.",
            "A short cutting phase, then lift.",
        ):
            with self.subTest(line=line):
                got = self.growing_plan(f"Protein {self.row}. Eat enough to recover and grow.", summary=line)
                self.assertTrue(any("never fat loss" in r for r in got), got)

    def test_other_words_for_a_cut_are_refused(self):
        """Round 28, review #9: "less than you burn", a loss in pounds, smaller portions."""
        for line in (
            "Eat enough protein and less than you burn.",
            "Drop 11.2 lb by eating smaller portions.",
            "Lose 5 kg before summer.",
            "Eat less on rest days.",
        ):
            with self.subTest(line=line):
                got = self.growing_plan(f"Protein {self.row}. Eat enough to recover and grow.", summary=line)
                self.assertTrue(any("never fat loss" in r for r in got), got)

    def test_a_teens_brief_has_no_fat_to_lose(self):
        self.assertNotIn("fat_to_lose", self.b17["gaps"])
        self.assertNotIn("fat_to_lose", [r["id"] for r in self.b17["to_account"]])
        self.assertIn("fat_to_lose", self.b18["gaps"])

    def test_the_waist_focus_is_refused(self):
        got = self.growing_plan(f"Protein {self.row}. Eat enough to recover and grow.", focus=["waist"])
        self.assertTrue(any("the waist is not the priority" in r for r in got), got)


class YoungestAgeTest(unittest.TestCase):
    """Round 28, review #8: only the year is known, so both gates count the youngest age it allows."""

    def test_born_in_december_2008_is_still_17(self):
        home = teen(2008)
        out, code = helpers.run(home, "plan-brief", today="2026-11-12")
        self.assertEqual(code, 0, out)
        self.assertEqual(read(home, "plan-brief.json")["priority"], "growing")

    def test_born_in_2010_may_be_15(self):
        out, code = helpers.run(helpers.new_home(), "details-save", '{"birth_year": "2010"}', today="2026-11-12")
        self.assertEqual(out.get("reasons"), ["Vitruvian is for ages 16 and up."])

    def test_on_new_years_eve_everyone_born_that_year_has_had_a_birthday(self):
        out, code = helpers.run(helpers.new_home(), "details-save", '{"birth_year": "2010"}', today="2026-12-31")
        self.assertEqual(code, 0, out)


class TheLineTest(unittest.TestCase):
    def test_body_says_it_at_17(self):
        self.assertEqual(card_of(teen(2008))["body"]["age_line"], card_mod.GROWING_LINE)

    def test_onboarding_says_it_at_16(self):
        self.assertEqual(card_of(teen(2009))["onboarding"]["age_line"], card_mod.GROWING_LINE)

    def test_not_at_18(self):
        c = card_of(teen(2007))
        self.assertEqual((c["body"]["age_line"], c["onboarding"]["age_line"]), ("", ""))

    def test_the_words(self):
        self.assertEqual(
            card_mod.GROWING_LINE,
            "Your ideal is set for a fully grown adult body. At 16–17 you're likely still growing, so treat the gaps "
            "as long-term direction, not a target.",
        )


if __name__ == "__main__":
    unittest.main()
