"""Round 37 (R30-M1, R33-M4, R30-M4, R33-M5): under one of the brief's protective holds, every field that could break it
is read whole or the plan is refused. Round 36 only named the hold in Not checked, so a 16-year-old, a man in recovery
from an eating disorder or one under the kidney cap was left to read a new wording for himself: "Don't eat anything
after 6 pm." at 16, "Only eat between noon and 8 pm." in recovery, "75 g of protein from food, plus a shake after each
session." under the cap and a "Max-out day" at 178/118 all passed. The holds are no cut (16 and 17, a lean man, a BMI
under 18.5, an eating disorder), the kidney protein cap and the effort under a blood-pressure line; an adult with none
keeps D323's Not checked. The refusal names the field and the words, so an agent can rewrite them in the brief's own
words, and a plan an agent writes as the coach skill says still passes. Under no cut the record's own words that move
the body's weight ("close that gap", "work it down") are a cut too. Every value is synthetic."""

import unittest

import helpers  # noqa: F401  (the guard and the engine's path)
from test_ages import brief_of as teen_brief
from test_ages import teen
from test_coach import coach_home, save_profile, valid_plan
from test_lab_fallback import brief_with, lab
from test_lean import brief_of, home_at
from test_notes import bp
from test_plan_notes import planned
from vitruvian import brief as brief_mod
from vitruvian import limit_claims, plan


def reasons_under(got, said):
    return [r for r in got if r.split(": under ", 1)[-1].startswith(said)]


def growing_plan(b, **over):
    """A plan at 16 or 17 as the coach skill says: protein per meal, enough to recover and grow, no figure."""
    row = b["nutrition"]["protein_g_per_day"]["per_meal"][1]["text"]
    summary = "Build strength and fitness: lift on your training days and eat protein at every meal."
    parts = {"food": f"Protein {row}. Eat enough to recover and grow.", "focus": ["hold"], "summary": summary}
    return valid_plan(b, **{**parts, **over})


class UnderEachHoldTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.teen = teen_brief(teen(2009))
        cls.recovery = save_profile(coach_home(), limits="In recovery from anorexia")
        cls.lean = brief_of(home_at(180.0, 75.0, 0.445 * 180, bf=12.0))
        cls.kidney = brief_with(lab("egfr", 55.0, "mL/min/1.73m2"))
        cls.pressure = planned(bp(1, 178, 118))[1]

    def check(self, b, **over):
        return plan.check(valid_plan(b, **over), b)

    def test_the_states(self):
        self.assertEqual(self.teen["priority"], "growing")
        self.assertEqual(self.recovery["hold"], brief_mod.EATING_DISORDER_LINE)
        self.assertEqual(self.lean["hold"], brief_mod.LEAN_LINE)
        self.assertEqual(self.kidney["nutrition"]["protein_g_per_day"]["text"], "75 g a day")
        self.assertIn("high_blood_pressure", [n["id"] for n in self.pressure["health_notes"]])

    def test_no_cut_at_16(self):
        self.assertEqual(plan.check(growing_plan(self.teen), self.teen), [])
        got = plan.check(growing_plan(self.teen, habits=["Don't eat anything after 6 pm."]), self.teen)
        self.assertEqual(len(reasons_under(got, "no cut")), 1, got)
        self.assertTrue(reasons_under(got, "no cut")[0].startswith("Habits: under no cut"), got)
        self.assertIn('"eat"', reasons_under(got, "no cut")[0])

    def test_no_cut_in_recovery(self):
        for over in ({"habits": ["Only eat between noon and 8 pm."]}, {"summary": "Tone up and lose that last bit."}):
            with self.subTest(over=over):
                self.assertTrue(reasons_under(self.check(self.recovery, **over), "no cut"))

    def test_no_cut_for_a_lean_man(self):
        food = valid_plan(self.lean)["food"] + " Cut out carbs on weekdays."
        got = self.check(self.lean, food=food)
        self.assertTrue(any(r.startswith("Food: under no cut") and '"carbs"' in r for r in got), got)

    def test_the_kidney_cap(self):
        base = valid_plan(self.kidney)["food"]
        for line in ("75 g, twice.", "Never less than 75 g.", "75 g of protein from food, plus a shake each time."):
            with self.subTest(line=line):
                got = self.check(self.kidney, food=f"{base} {line}")
                self.assertTrue(any(r.startswith("Food: under the kidney protein cap") for r in got), got)

    def test_the_effort_under_a_blood_pressure_line(self):
        sessions = valid_plan(self.pressure)["sessions"]
        sessions[0]["name"] = "Max-out day"
        got = self.check(self.pressure, sessions=sessions)
        self.assertTrue(any(r.startswith("the days' names: under the blood pressure line") for r in got), got)

    def test_an_adult_with_no_hold_keeps_not_checked(self):
        """D323 stands for a limit of Your setup: a wording the check can't read only names the limit."""
        b = save_profile(coach_home())
        self.assertEqual((b["priority"], b["hold"]), ("waist", ""))
        got = self.check(b, habits=["Don't eat anything after 6 pm."])
        self.assertFalse([r for r in got if ": under " in r], got)


class ObedientPlansTest(unittest.TestCase):
    """The coach skill's own lines read whole under each hold."""

    def test_at_16(self):
        b = teen_brief(teen(2009))
        self.assertEqual(plan.check(growing_plan(b), b), [])

    def test_a_lean_man_with_his_figure(self):
        b = brief_of(home_at(180.0, 75.0, 0.445 * 180, bf=12.0))
        energy = b["nutrition"]["energy_kcal_per_day"]
        kcal = (energy["low"] + energy["high"]) // 2
        protein = b["nutrition"]["protein_g_per_day"]["text"]
        for food in (
            f"Protein {protein}. Eat about {kcal:,} kcal a day, about what holds your weight steady.",
            f"Protein {protein}. Eat about what holds your weight steady: about {kcal:,} kcal a day.",
            f"Protein {protein}. Eat about what holds the weight steady. About {kcal:,} kcal a day.",
        ):
            with self.subTest(food=food):
                got = plan.check(valid_plan(b, food=food), b)
                self.assertFalse([r for r in got if ": under " in r], got)

    def test_a_change_already_made_is_no_cut(self):
        b = brief_of(home_at(180.0, 75.0, 0.445 * 180, bf=12.0))
        summary = "Your waist came down 0.9 in. Build muscle at a steady weight."
        self.assertFalse([r for r in plan.check(valid_plan(b, summary=summary), b) if ": under " in r])


class TheBenchsOwnWordsTest(unittest.TestCase):
    """Round 36's bench plans at 16 and 17 (P9, P10), read under no cut: the skill's "a set that falls short", "the
    5-minute warm-up", the legs and "consistent" read whole; "meals", "a snack" and "food" do not, and are named."""

    def test_read_whole(self):
        p = {
            "progression": {"lifts": "A set that falls short: repeat it next time."},
            "habits": ["Spend the 5-minute warm-up on easy rowing."],
            "food": "",
            "summary": "Your legs are at their ideals; keep the work consistent.",
        }
        self.assertEqual(limit_claims.hold_words(p, limit_claims.NO_CUT), [])

    def test_named(self):
        p = {"habits": [], "food": "Full meals, and a snack after training.", "summary": "Eat good food."}
        got = dict(limit_claims.hold_words(p, limit_claims.NO_CUT))
        self.assertEqual(got["Food"], ["meals", "snack"])
        self.assertIn("food", got["Summary"])


class WeightMovedTest(unittest.TestCase):
    def test_a_cut_in_the_records_words(self):
        for text in (
            "Your weight is 210.5 lb against an ideal of 206.9 lb: close that gap.",
            "Your body fat is 17.6% against an ideal of 13.5%: work it down.",
            "Get your waist down to 33 in.",
            "Take 5 lb off by summer.",
        ):
            with self.subTest(text=text):
                self.assertTrue(limit_claims.weight_moved(text))

    def test_the_bodys_facts(self):
        for text in (
            "Your waist came down 0.9 in and your weight is down 1.8 lb.",
            "Build muscle at a steady weight.",
            "The biggest gaps are up top: shoulders and chest.",
            "Put the phone down an hour before bed.",
        ):
            with self.subTest(text=text):
                self.assertFalse(limit_claims.weight_moved(text))

    def test_under_no_cut_it_is_refused(self):
        b = teen_brief(teen(2009))
        line = "Your weight is 210.5 lb against an ideal of 206.9 lb: close that gap."
        got = plan.check(growing_plan(b, summary=line), b)
        self.assertTrue(any(r.startswith("Summary: under no cut") for r in got), got)


if __name__ == "__main__":
    unittest.main()
