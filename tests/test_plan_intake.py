"""The intake range (D184): what a plan may state to eat. The engine works it out from the index as it
does the protein range, the agent chooses any figure inside it or none, and plan-check holds the food
line to it. 500 kcal is the cap and it never grows with the fat to lose."""

import os
import unittest

import helpers
import oracle_vitruvian as oracle
from helpers import entry
from test_coach import HOME_GYM, profile_save, protein_text, read, valid_plan
from vitruvian import plan, plan_binding, plan_intake, reference

TODAY = "2026-10-30"
H = 180.0
LEAN_IDEAL = 22.0 * 1.8**2


def home_at(weight_kg, waist_cm, bf=None, today=TODAY, waist_day="2026-10-29"):
    """A person with a saved setup (HOME_GYM): a waist, three weigh-ins, and a measured body fat if given."""
    home = helpers.new_home()
    rows = [entry("height", H, "2026-10-01", "onboarding"), entry("waist", waist_cm, waist_day)]
    rows += [entry("weight", weight_kg, d, "quick") for d in ("2026-10-28", "2026-10-29", "2026-10-30")]
    if bf is not None:
        rows.append(entry("body_fat_pct", bf, "2026-10-29", "document"))
    helpers.write_index(home, rows)
    out, code = profile_save(home, HOME_GYM)
    assert code == 0, out
    return home


def brief_of(home, today=TODAY):
    out, code = helpers.run(home, "plan-brief", today=today)
    assert code == 0, out
    return read(home, "plan-brief.json")


def of(b):
    return b["nutrition"]["intake_kcal_per_day"]


def energy_of(b):
    return b["nutrition"]["energy_kcal_per_day"]


def days_of(b):
    return b["training_profile"]["days_per_week"]


WAIST_OVER = 0.445 * H + 8
AT_IDEAL = 0.445 * H


class TheRangeTest(unittest.TestCase):
    def test_fat_to_lose_runs_from_500_under_the_midpoint_to_the_midpoint(self):
        b = brief_of(home_at(95.0, WAIST_OVER, 22.0))
        self.assertEqual(b["priority"], "waist")
        lean = 95.0 * 0.78
        low, high = oracle.intake_range(lean, days_of(b), cutting=True)
        self.assertEqual((of(b)["low"], of(b)["high"]), (low, high))
        self.assertEqual(high - low, 500)
        self.assertEqual(of(b)["text"], f"{low:,}–{high:,} kcal a day")

    def test_its_top_is_the_estimates_midpoint_not_the_rounded_ends(self):
        b = brief_of(home_at(95.0, WAIST_OVER, 22.0))
        mid = (370 + 21.6 * 95.0 * 0.78) * oracle.activity_factor(days_of(b))
        self.assertEqual(of(b)["high"], oracle.to50(mid))
        self.assertEqual(of(b)["low"], oracle.to50(mid - 500))

    def test_holding_is_the_energy_range(self):
        b = brief_of(home_at(LEAN_IDEAL / 0.865, AT_IDEAL, 13.5))
        self.assertEqual(b["priority"], "hold")
        self.assertEqual((of(b)["low"], of(b)["high"]), (energy_of(b)["low"], energy_of(b)["high"]))

    def test_holding_with_fat_to_lose_is_still_the_energy_range(self):
        b = brief_of(home_at(90.0, AT_IDEAL, 20.0))
        self.assertEqual(b["priority"], "hold")
        self.assertNotEqual(b["gaps"]["fat_to_lose"], "none")
        self.assertEqual((of(b)["low"], of(b)["high"]), (energy_of(b)["low"], energy_of(b)["high"]))

    def test_muscle_to_build_and_no_fat_is_the_energy_range_with_no_surplus(self):
        b = brief_of(home_at(60.0 / 0.87, AT_IDEAL, 13.0))
        self.assertEqual(b["gaps"]["fat_to_lose"], "none")
        self.assertNotEqual(b["gaps"]["muscle_to_build"], "none")
        self.assertEqual((of(b)["low"], of(b)["high"]), (energy_of(b)["low"], energy_of(b)["high"]))

    def test_a_waist_over_with_no_fat_to_lose_gets_no_cut(self):
        """Above ideal lean at 13.5%, a big waist gets no cut: there is no fat to size one from, and he is at his own
        ideal weight (D184), so since round 29 his priority holds it whatever his waist."""
        b = brief_of(home_at(80.0 / 0.865, WAIST_OVER, 13.5))
        self.assertEqual(b["priority"], "hold")
        self.assertEqual(b["gaps"]["fat_to_lose"], "none")
        self.assertEqual((of(b)["low"], of(b)["high"]), (energy_of(b)["low"], energy_of(b)["high"]))

    def test_the_cap_does_not_grow_with_the_fat(self):
        spans = []
        for bf in (16.0, 25.0, 40.0):
            r = of(brief_of(home_at(120.0, WAIST_OVER + 40, bf)))
            spans.append(r["high"] - r["low"])
        self.assertEqual(spans, [500, 500, 500])

    def test_none_before_days_a_week_are_known(self):
        home = helpers.new_home()
        rows = [entry("height", H, "2026-10-01", "onboarding"), entry("waist", WAIST_OVER, "2026-10-29")]
        rows += [entry("weight", 95.0, "2026-10-29", "quick")]
        helpers.write_index(home, rows)
        self.assertIsNone(of(brief_of(home)))

    def test_the_500_is_no_number_to_trace(self):
        b = brief_of(home_at(95.0, WAIST_OVER, 22.0))
        food = f"Protein {protein_text(b)}. Run a 500 kcal deficit, a little under your energy use."
        self.assertTrue(any("500 kcal" in r for r in plan.check(valid_plan(b, food=food), b)))


class TheFoodLineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = brief_of(home_at(95.0, WAIST_OVER, 22.0))
        cls.hold = brief_of(home_at(LEAN_IDEAL / 0.865, AT_IDEAL, 13.5))
        cls.low, cls.high = of(cls.b)["low"], of(cls.b)["high"]
        cls.row = cls.b["nutrition"]["protein_g_per_day"]["per_meal"][1]["text"]

    def food(self, line, b=None):
        b = b or self.b
        return plan.check(valid_plan(b, food=f"Protein {self.row}. {line}"), b)

    def hold_plan(self, food):
        return valid_plan(self.hold, food=food, focus=["hold"], summary="Keep what you have.")

    def eat(self, kcal):
        return self.food(f"Eat a little under your daily energy use: about {kcal:,} kcal a day.")

    def test_either_end_passes(self):
        self.assertEqual(self.eat(self.low), [])
        self.assertEqual(self.eat(self.high), [])

    def test_anywhere_inside_passes(self):
        for kcal in (self.low + 1, self.low + 137, self.low + 250, self.high - 1):
            self.assertEqual(self.eat(kcal), [], kcal)

    def test_a_figure_under_it_is_refused(self):
        got = self.eat(self.low - 1)
        self.assertTrue(any("is outside your intake range" in r for r in got), got)

    def test_a_figure_over_it_is_refused(self):
        got = self.eat(self.high + 1)
        self.assertTrue(any("is outside your intake range" in r for r in got), got)

    def test_the_refusal_is_one_sentence_with_the_range(self):
        got = [r for r in self.eat(self.high + 50) if "kcal" in r]
        self.assertEqual(len(got), 1, got)
        self.assertIn(of(self.b)["text"], got[0])

    def test_the_energy_ranges_top_is_outside_a_cut(self):
        energy = energy_of(self.b)
        got = self.food(f"Your daily energy use is about {energy['text']}; eat a little under it.")
        self.assertTrue(any("is outside your intake range" in r for r in got), got)

    def test_calories_is_the_same_unit(self):
        got = self.food(f"Eat a little under your energy use, {self.high + 100:,} calories a day.")
        self.assertTrue(any("is outside your intake range" in r for r in got), got)
        self.assertEqual(self.food(f"Eat a little under your energy use, {self.low + 100:,} calories a day."), [])

    def test_a_figure_for_a_meal_is_outside_it(self):
        got = self.food("Eat a little under your energy use, 700 kcal a meal.")
        self.assertTrue(any("is outside your intake range" in r for r in got), got)

    def test_a_range_one_end_out_is_refused(self):
        got = self.food(f"Eat under your energy use, {self.low - 50:,}–{self.low + 100:,} kcal a day.")
        self.assertTrue(any("is outside your intake range" in r for r in got), got)

    def test_with_no_fat_to_lose_a_range_inside_or_no_figure_passes(self):
        """D190 asks for one figure only with fat to lose; otherwise D184 stands."""
        energy = energy_of(self.hold)
        row = self.hold["nutrition"]["protein_g_per_day"]["per_meal"][1]["text"]
        self.assertEqual(self.hold["gaps"]["fat_to_lose"], "none")
        for tail in ("", f", {energy['low'] + 50:,}–{energy['low'] + 100:,} kcal a day"):
            line = f"Protein {row}. Eat about what holds the weight steady{tail}."
            self.assertEqual(plan.check(self.hold_plan(line), self.hold), [], tail)

    def test_holding_takes_the_whole_energy_range(self):
        energy = energy_of(self.hold)
        row = self.hold["nutrition"]["protein_g_per_day"]["per_meal"][1]["text"]
        for kcal in (energy["low"], (energy["low"] + energy["high"]) // 2 + 3, energy["high"]):
            line = f"Protein {row}. Eat about what holds the weight steady, about {kcal:,} kcal a day."
            self.assertEqual(plan.check(self.hold_plan(line), self.hold), [], kcal)
        line = f"Protein {row}. Eat about what holds the weight steady, about {energy['high'] + 50:,} kcal a day."
        got = plan.check(self.hold_plan(line), self.hold)
        self.assertTrue(any("is outside your intake range" in r for r in got), got)

    def test_a_rate_stays_refused_beside_a_figure(self):
        got = self.food(f"Eat a little under your energy use, {self.low + 100:,} kcal a day, to lose 1 lb a week.")
        self.assertTrue(got)

    def test_the_summary_keeps_the_tracer(self):
        """The range trace is the food line's alone."""
        p = valid_plan(self.b)
        p["summary"] += f" Eat {self.low + 137:,} kcal a day."
        self.assertTrue(any(f"{self.low + 137:,} kcal" in r for r in plan.check(p, self.b)))

    def test_binding_never_calls_a_figure_the_wrong_number(self):
        line = f"Your energy use: eat {self.low + 137:,} kcal a day."
        self.assertEqual(plan_binding.check({"food": line}, self.b), [])

    def test_without_a_range_the_tracer_still_refuses(self):
        b = {**self.b, "nutrition": {**self.b["nutrition"], "intake_kcal_per_day": None}}
        got = self.food(f"Eat a little under your energy use, {self.low + 137:,} kcal a day.", b)
        self.assertTrue(any("is not in the brief" in r for r in got), got)


class ElsewhereTest(unittest.TestCase):
    """N31: "Eat 3,350 kcal a day." in the summary dodged the food line's rule, on a number the tracer holds."""

    @classmethod
    def setUpClass(cls):
        cls.b = brief_of(home_at(95.0, WAIST_OVER, 22.0))
        cls.top = energy_of(cls.b)["high"]

    def summary(self, line):
        p = valid_plan(self.b)
        p["summary"] += " " + line
        return [r for r in plan.check(p, self.b) if "kcal" in r]

    def test_naming_the_energy_use_after_the_figure_clears_nothing(self):
        """10-review: the words "energy use" cleared the whole sentence."""
        got = self.refusal(f"Eat {self.top:,} kcal, your energy use.")
        self.assertTrue(any("intake range" in r for r in got), got)

    def test_every_way_of_saying_eat_it(self):
        for verb in (
            "Consume",
            "Keep consuming",
            "Have",
            "Keep having",
            "Get",
            "Keep getting",
            "Hit",
            "Keep hitting",
            "Go for",
        ):
            got = self.refusal(f"{verb} {self.top:,} kcal a day.")
            self.assertTrue(any("intake range" in r for r in got), verb)

    def test_the_estimate_stated_after_its_name_stays_a_fact(self):
        energy = energy_of(self.b)["text"]
        self.assertEqual(self.refusal(f"Your daily energy use is about {energy}."), [])
        self.assertEqual(self.refusal(f"Eat a little under your energy use of {self.top:,} kcal."), [])

    def test_a_figure_with_no_order_stays_the_tracers(self):
        self.assertEqual(self.refusal(f"You burn about {self.top:,} kcal a day."), [])

    def refusal(self, line):
        return [r for r in plan_intake.check_elsewhere({"summary": line}, self.b)]

    def test_an_order_to_eat_outside_the_range_is_refused(self):
        got = self.summary(f"Eat {self.top:,} kcal a day.")
        self.assertTrue(any("is outside your intake range" in r for r in got), got)

    def test_other_words_for_it(self):
        for line in (
            f"Aim for {self.top:,} kcal a day.",
            f"Your target is {self.top:,} kcal.",
            f"Keep to {self.top:,} calories.",
        ):
            self.assertTrue(self.summary(line), line)

    def test_a_habit_too(self):
        p = valid_plan(self.b, habits=[f"Eat {self.top:,} kcal on lifting days"])
        self.assertTrue(any("is outside your intake range" in r for r in plan.check(p, self.b)))

    def test_the_estimate_stated_as_a_fact_passes(self):
        text = energy_of(self.b)["text"]
        self.assertEqual(self.summary(f"Your daily energy use is about {text}."), [])

    def test_a_kcal_figure_with_no_order_to_eat_is_the_tracers(self):
        self.assertEqual(self.summary(f"That is about {self.top:,} kcal a day at most."), [])

    def test_a_fact_and_an_order_in_one_clause_passes(self):
        """It names the energy use, so it reads as that: the word list's limit, and the line is true."""
        self.assertEqual(self.summary(f"Eat a little under your energy use of {self.top:,} kcal."), [])

    def test_the_food_line_is_read_once(self):
        food = f"Protein {protein_text(self.b)}. Eat a little under your energy use, {self.top:,} kcal a day."
        got = [r for r in plan.check(valid_plan(self.b, food=food), self.b) if "intake range" in r]
        self.assertEqual(len(got), 1, got)

    def test_no_range_reads_nothing(self):
        b = {**self.b, "nutrition": {**self.b["nutrition"], "intake_kcal_per_day": None}}
        self.assertEqual(plan_intake.check_elsewhere({"summary": f"Eat {self.top:,} kcal a day."}, b), [])


class OldTapeTest(unittest.TestCase):
    """D185: old tape changes nothing here. A figure inside the range needs no phrase."""

    def test_a_figure_inside_the_range_passes_on_old_tape(self):
        b = brief_of(home_at(95.0, WAIST_OVER, waist_day="2026-09-24"))
        row = b["nutrition"]["protein_g_per_day"]["per_meal"][1]["text"]
        food = f"Protein {row}. Eat a little under your energy use, about {of(b)['low'] + 137:,} kcal a day."
        self.assertEqual([r for r in plan.check(valid_plan(b, food=food), b) if "food" in r], [])


class EvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = reference.sources()
        cls.term = next(t for t in cls.src["terms"] if t["id"] == "energy")

    def test_definitions_says_what_it_is(self):
        self.assertIn("Energy use", self.term["text"])
        self.assertIn("intake range", self.term["text"])

    def test_every_source_is_there_with_its_id(self):
        cites = " ".join(c["cite"] for c in self.term["citations"])
        for pmid in ("34623696", "21558571", "28630601"):
            self.assertIn(pmid, cites)

    def test_no_rate_on_the_screen(self):
        cites = " ".join(c["cite"] for c in self.term["citations"])
        for word in ("a week", "per week", "weekly"):
            self.assertNotIn(word, self.term["text"] + cites)

    def test_the_card_carries_it(self):
        home = home_at(95.0, WAIST_OVER, 22.0)
        rows = helpers.run(home, "card", today=TODAY)[0]["reference"]["terms"]["rows"]
        row = next(r for r in rows if "intake range" in r["text"])
        self.assertIn("PMID 34623696", row["evidence"])


class FatToLoseTest(unittest.TestCase):
    """2026-11-09: with fat to lose the food line names one daily calorie figure from the intake
    range, under either priority (D190)."""

    @classmethod
    def setUpClass(cls):
        cls.b = brief_of(home_at(95.0, WAIST_OVER, 22.0))
        cls.low, cls.high = of(cls.b)["low"], of(cls.b)["high"]
        cls.row = cls.b["nutrition"]["protein_g_per_day"]["per_meal"][1]["text"]

    def food(self, line, b=None):
        b = b or self.b
        return plan.check(valid_plan(b, food=f"Protein {self.row}. {line}"), b)

    def asked(self, reasons):
        return any(r.startswith("food: there is fat to lose: name one daily calorie figure") for r in reasons)

    def test_the_gap_reads_as_fat_to_lose_only_above_zero(self):
        for text, want in (("9.4 lb", True), ("1,204 lb", True), ("none", False), ("0.0 lb", False), ("", False)):
            self.assertEqual(plan_intake.fat_to_lose({"gaps": {"fat_to_lose": text}}), want, text)
        self.assertFalse(plan_intake.fat_to_lose({"gaps": None}))
        self.assertFalse(plan_intake.fat_to_lose({}))

    def test_no_figure_is_refused(self):
        self.assertNotEqual(self.b["gaps"]["fat_to_lose"], "none")
        self.assertTrue(self.asked(self.food("Eat a little under your daily energy use.")))

    def test_one_figure_inside_passes(self):
        self.assertEqual(
            self.food(f"Eat a little under your daily energy use: about {self.low + 150:,} kcal a day."), []
        )

    def test_a_range_or_two_figures_is_not_one(self):
        for line in (
            f"Eat under your energy use, {self.low + 50:,}–{self.low + 100:,} kcal a day.",
            f"Eat under your energy use: {self.low + 50:,} kcal on lifting days, {self.low:,} kcal on others.",
        ):
            self.assertTrue(self.asked(self.food(line)), line)

    def test_one_figure_outside_is_refused_as_outside(self):
        got = self.food(f"Eat a little under your daily energy use: about {self.high + 100:,} kcal a day.")
        self.assertTrue(any("is outside your intake range" in r for r in got), got)
        self.assertFalse(self.asked(got), got)

    def test_at_the_waists_ideal_with_fat_to_lose_is_lean(self):
        """Round 28: a man at the waist's ideal is lean, whatever his weight, so he holds it and needs no figure."""
        hold = brief_of(home_at(90.0, AT_IDEAL, 20.0))
        self.assertEqual(hold["priority"], "hold")
        self.assertNotEqual(hold["hold"], "")
        self.assertNotEqual(hold["gaps"]["fat_to_lose"], "none")
        energy = energy_of(hold)
        row = hold["nutrition"]["protein_g_per_day"]["per_meal"][1]["text"]

        def check_food(tail):
            p = valid_plan(hold, food=f"Protein {row}. Eat about what holds the weight steady{tail}.", focus=["hold"])
            return plan.check({**p, "summary": "Keep what you have."}, hold)

        self.assertFalse(self.asked(check_food("")))
        self.assertEqual(check_food(f", about {energy['low'] + 100:,} kcal a day"), [])


class SkillTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(helpers.REPO, "agents", "skills", "vitruvian-coach", "SKILL.md"), encoding="utf-8") as f:
            cls.text = " ".join(f.read().split())

    def test_one_figure_with_fat_to_lose_else_one_or_none(self):
        """D190 (amends D184's "or none" with fat to lose)."""
        self.assertIn(
            'State one daily calorie figure from `intake_kcal_per_day` when `gaps.fat_to_lose` is not "none"', self.text
        )
        self.assertIn("otherwise one or none", self.text)

    def test_never_a_rate(self):
        self.assertIn("Never a rate per week, never pacing", self.text)

    def test_the_example_names_no_figure(self):
        """An example naming the floor put it in 10 of 10 waist plans (D183), and one showing where the figure
        goes was copied whole, foods dropped, in round 16 (D190): the rule says it, the example doesn't."""
        start = self.text.index('"food":"Protein')
        self.assertNotIn("kcal", self.text[start : self.text.index('"summary"', start)])

    def test_either_priority_may_state_one(self):
        self.assertIn("under either priority", self.text)


if __name__ == "__main__":
    unittest.main()
