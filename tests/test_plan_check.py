"""plan-check's rules against the index (the second apply round, D179): each refuses a plan that
misstates what the brief holds, and passes the same plan stated fairly."""

import json
import os
import unittest

import helpers
import scenarios
from scenarios import d
from test_coach import (
    HOME_GYM,
    accounted_rows,
    calorie_line,
    check,
    coach_home,
    egfr,
    exercise,
    one_day,
    profile_save,
    protein_text,
    read,
    run_coach,
    valid_plan,
)
from test_plan_notes import add
from vitruvian import brief, plan, plan_index


class EveryValueIsCurrentTest(unittest.TestCase):
    """D185: the check treats every value as current. An old value needs no phrase and no hedge; the
    person sees its date in the attention color and updates it."""

    @classmethod
    def setUpClass(cls):
        home = helpers.new_home()
        entries = scenarios.height_only()
        entries += [helpers.entry("weight", 90.0, d(40), unit="kg"), helpers.entry("waist", 92.0, d(36))]
        helpers.write_index(home, entries)
        out, code = profile_save(home, HOME_GYM)
        assert code == 0, out
        out, code = helpers.run(home, "plan-brief")
        assert code == 0, out
        cls.b = read(home, "plan-brief.json")
        cls.waist = next(s for s in cls.b["sites"] if s["id"] == "waist")

    def reasons(self, **over):
        return plan.check(valid_plan(self.b, **over), self.b)

    def test_the_old_waist_stated_plainly_passes(self):
        summary = f"Build muscle at a steady weight. Your waist is {self.waist['you']}, ideal {self.waist['ideal']}."
        self.assertEqual(self.reasons(summary=summary), [])

    def test_what_rests_on_old_tape_passes_too(self):
        fat = self.b["gaps"]["fat_to_lose"]
        energy = self.b["nutrition"]["energy_kcal_per_day"]["text"]
        lead = f"Your waist is {self.waist['you']}, ideal {self.waist['ideal']}."
        summary = f"{lead} Build muscle at a steady weight: you have {fat} of fat to lose. You use about {energy}."
        self.assertEqual(self.reasons(summary=summary), [])

    def test_the_check_has_no_such_rule(self):
        self.assertFalse(hasattr(plan_index, "check_stale"))
        self.assertFalse(hasattr(plan_index, "stale_rows"))


class AccountedTest(unittest.TestCase):
    """C3: every `to_account` id is in focus, in a row, or stated. It proves nothing was dropped."""

    @classmethod
    def setUpClass(cls):
        home = coach_home()
        run_coach(home)
        cls.b = read(home, "plan-brief.json")
        cls.ids = [u["id"] for u in cls.b["to_account"]]

    def reasons(self, rows, **over):
        return plan.check(valid_plan(self.b, accounted=rows, **over), self.b)

    def test_the_brief_has_something_to_account(self):
        self.assertIn("hips", self.ids)
        self.assertIn("fat_to_lose", self.ids)

    def test_a_missing_id_is_refused(self):
        rows = accounted_rows(self.b, valid_plan(self.b))
        rows[0]["ids"].remove("hips")
        reasons = self.reasons(rows)
        self.assertEqual([r for r in reasons if "not accounted for" in r], [reasons[0]])
        self.assertIn("hips", reasons[0])

    def test_a_group_row_passes(self):
        self.assertEqual(plan.check(valid_plan(self.b), self.b), [])

    def test_an_id_not_in_to_account_is_refused(self):
        rows = accounted_rows(self.b, valid_plan(self.b)) + [{"ids": ["ferritin"], "line": "This one is fine here."}]
        self.assertTrue(any('"ferritin" is not in the brief' in r for r in self.reasons(rows)))

    def test_a_focus_site_needs_no_row(self):
        focus = valid_plan(self.b)["focus"]
        self.assertTrue(set(focus) <= set(self.ids) | {"waist", "shoulders", "chest"})
        self.assertEqual(plan.check(valid_plan(self.b), self.b), [])

    def test_a_stated_value_needs_no_row(self):
        fat = self.b["gaps"]["fat_to_lose"]
        p = valid_plan(self.b, summary=f"Lose fat, {fat} of it, and keep muscle.")
        for row in p["accounted"]:
            row["ids"] = [i for i in row["ids"] if i != "fat_to_lose"]
        self.assertEqual(plan.check(p, self.b), [])

    def test_no_key_at_all_is_a_missing_id_not_a_crash(self):
        p = valid_plan(self.b)
        del p["accounted"]
        self.assertTrue(any("not accounted for" in r for r in plan.check(p, self.b)))

    def test_a_plan_with_nothing_to_account_needs_no_rows(self):
        b = {**self.b, "to_account": []}
        self.assertEqual(plan.check(valid_plan(b), b), [])

    def test_at_most_eight_rows(self):
        rows = [{"ids": [i], "line": "These follow as the plan goes on."} for i in self.ids][:9]
        self.assertTrue(len(rows) == 9 and any("at most 8 rows" in r for r in self.reasons(rows)))

    def test_at_most_ten_ids_a_row(self):
        """5-review item 5: one row of 28 ids is a stamp, not an account."""
        wanted = [{"id": f"id{n}", "label": "x", "kind": "ideal", "value": ""} for n in range(11)]
        b = {**self.b, "to_account": wanted}
        p = valid_plan(b, accounted=[{"ids": [u["id"] for u in wanted], "line": "These follow as you go."}])
        self.assertTrue(any("1 to 10 ids" in r for r in plan.check(p, b)))

    def test_a_line_is_at_least_three_words(self):
        for line in ("Later.", "x", "Not now."):
            rows = [{**r, "line": line} for r in accounted_rows(self.b, valid_plan(self.b))]
            self.assertTrue(any("3 words or more" in r for r in self.reasons(rows)), line)

    def test_three_words_pass(self):
        rows = [{**r, "line": "Follows the fat."} for r in accounted_rows(self.b, valid_plan(self.b))]
        self.assertEqual(self.reasons(rows), [])

    def test_a_line_is_at_most_80_characters(self):
        rows = [{**r, "line": "word " * 17} for r in accounted_rows(self.b, valid_plan(self.b))]
        self.assertTrue(any("80 characters" in r for r in self.reasons(rows)))

    def test_a_line_goes_through_the_wording_rules(self):
        rows = accounted_rows(self.b, valid_plan(self.b))
        rows[0]["line"] = "This waits for a new check-in."
        self.assertEqual(plan.check(valid_plan(self.b, accounted=rows), self.b), [])
        rows[0]["line"] = "Your disease follows the fat."
        self.assertTrue(any("blocked word in an accounted line" in r for r in self.reasons(rows)))

    def test_every_wrong_shape_is_refused_without_a_crash(self):
        for rows in ("x", {}, 3, ["x"], [{}], [{"ids": "hips", "line": "a b c"}], [{"ids": [3], "line": "a b c"}]):
            self.assertTrue(self.reasons(rows), rows)

    def test_a_stop_plan_accounts_for_nothing(self):
        b = {**self.b, "stop_flags": [{"id": "blood_pressure", "text": "x"}]}
        p = {"format": plan.FORMAT, "brief_id": b["brief_id"], "summary": plan.DOCTOR}
        self.assertEqual(plan.check({**p, "focus": [], "sessions": [], "habits": [], "food": ""}, b), [])
        reasons = plan.check({**p, "accounted": [{"ids": ["hips"], "line": "a b c"}]}, b)
        self.assertIn("a stop flag is active: accounted must be empty", reasons)

    def test_the_format_is_8_and_older_plans_still_show(self):
        """D190: one progression line per kind is format 8; a format-7 plan's one line still shows."""
        self.assertEqual(plan.FORMAT, 8)
        self.assertTrue({3, 4, 5, 6, 7} <= set(plan.SHOWN_FORMATS))


class AccountedNotPaintedTest(unittest.TestCase):
    def test_it_is_kept_with_the_plan_and_never_on_the_card(self):
        home = coach_home()
        run_coach(home)
        b = read(home, "plan-brief.json")
        p = valid_plan(b)
        out, code = check(home, p)
        self.assertEqual(code, 0, out)
        saved = read(home, os.path.join("plans", "2026-10-30.json"))
        self.assertEqual(saved["accounted"], p["accounted"])
        card = helpers.run(home, "card")[0]
        self.assertEqual(card["plan"]["state"], "active")
        self.assertNotIn("accounted", json.dumps(card))


class PerMealFoodTest(unittest.TestCase):
    """C21: the food line gives protein per meal with one of the brief's rows, whole."""

    @classmethod
    def setUpClass(cls):
        home = coach_home()
        run_coach(home)
        cls.b = read(home, "plan-brief.json")
        cls.rows = cls.b["nutrition"]["protein_g_per_day"]["per_meal"]

    def food_reasons(self, food):
        return [r for r in plan.check(valid_plan(self.b, food=food), self.b) if "per meal" in r]

    def test_any_row_passes(self):
        for row in self.rows:
            self.assertEqual(self.food_reasons(f"Protein {row['text']}; eat a little under your energy use."), [])

    def test_no_row_is_refused(self):
        self.assertTrue(self.food_reasons("Protein at every meal; eat a little under your energy use."))

    def test_a_row_with_no_count_is_refused(self):
        """5-review item 6 (r9): "30–40 g a meal" passed the prototype."""
        bare = self.rows[2]["text"].split(" across")[0]
        self.assertTrue(self.food_reasons(f"Protein {bare}; eat a little under your energy use."))

    def test_a_kidney_record_needs_none(self):
        nutrition = {**self.b["nutrition"]}
        nutrition["protein_g_per_day"] = {**nutrition["protein_g_per_day"], "per_meal": [], "kidney": "x"}
        b = {**self.b, "nutrition": nutrition}
        food = "Eat a little under your daily energy use."
        self.assertEqual([r for r in plan.check(valid_plan(b, food=food), b) if "per meal" in r], [])

    def test_a_stated_calorie_figure_from_the_range_passes(self):
        """D184: the agent may state a figure from the intake range; tests/test_plan_intake.py holds the rule."""
        intake = self.b["nutrition"]["intake_kcal_per_day"]
        food = f"Protein {self.rows[1]['text']}. Eat {intake['high']:,} kcal a day, a little under your energy use."
        self.assertEqual(plan.check(valid_plan(self.b, food=food), self.b), [])

    def test_a_calorie_figure_outside_the_range_stays_refused(self):
        food = f"Protein {self.rows[1]['text']}. Eat 1,800 kcal a day, a little under your energy use."
        self.assertTrue(any("1,800 kcal" in r for r in plan.check(valid_plan(self.b, food=food), self.b)))


class FoodSkillTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(helpers.REPO, "agents", "skills", "vitruvian-coach", "SKILL.md"), encoding="utf-8") as f:
            cls.skill = f.read()

    def test_the_skill_asks_for_a_calorie_number_with_fat_to_lose(self):
        """D190 (amends D184's "or none"): with fat to lose the food line names one figure."""
        self.assertNotIn("not an intake target", self.skill)
        self.assertIn("State one daily calorie figure from `intake_kcal_per_day` when `gaps.fat_to_lose`", self.skill)

    def test_the_skill_names_the_row_and_its_whole_text(self):
        self.assertIn("one row of `per_meal`, copied whole", self.skill)

    def test_the_example_food_line_meets_the_rule(self):
        self.assertIn("a meal across 4 meals", self.skill)


class ToAccountTest(unittest.TestCase):
    """B6: the list of facts, in order. It reads a site's `gap`, never its `status` (N-10)."""

    def entries(self):
        return [
            helpers.entry("weight", 90.0, d(2), unit="kg"),
            helpers.entry("waist", 92.0, d(3)),
            helpers.entry("pushups", 30.0, d(3), unit="count"),
            helpers.entry("sit_to_stand", 10.0, d(3), unit="count"),
            helpers.entry("steps", 5000.0, d(3), unit="count"),
            helpers.entry("resting_hr", 55.0, d(3), unit="bpm"),
            helpers.entry("hrv_sdnn", 60.0, d(10), unit="ms"),
            helpers.entry("hrv_sdnn", 40.0, d(1), unit="ms"),
        ]

    def brief(self, entries):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only() + entries)
        helpers.run(home, "plan-brief")
        return read(home, "plan-brief.json")

    def test_the_kinds_in_order(self):
        rows = self.brief(self.entries())["to_account"]
        kinds = [r["kind"] for r in rows]
        self.assertEqual(kinds, sorted(kinds, key=["ideal", "gap", "trend", "hrv"].index))

    def test_unmet_ideals_only(self):
        b = self.brief(self.entries())
        ids = {r["id"]: r for r in b["to_account"]}
        self.assertEqual(ids["waist"]["kind"], "ideal")
        self.assertEqual((ids["steps"]["kind"], ids["pushups"]["kind"]), ("ideal", "ideal"))
        for met_or_unknown in ("sit_to_stand", "vo2max", "resting_hr", "neck"):
            self.assertNotIn(met_or_unknown, ids)

    def test_fitness_met_is_a_floor_and_null_until_tested(self):
        tests = {r["id"]: r["met"] for r in self.brief(self.entries())["fitness"]}
        self.assertEqual(tests, {"vo2max": None, "pushups": False, "one_leg_stand": None, "sit_to_stand": True})

    def test_a_gap_carries_its_number_and_a_zero_gap_is_left_out(self):
        rows = {r["id"]: r for r in self.brief(self.entries())["to_account"]}
        self.assertEqual(rows["fat_to_lose"]["kind"], "gap")
        self.assertRegex(rows["fat_to_lose"]["value"], r"^\d+ lb$")
        kept = brief.gap_rows({"fat_to_lose": "14 lb", "muscle_to_build": "0 lb"})
        self.assertEqual([r["id"] for r in kept], ["fat_to_lose"])
        self.assertEqual(brief.gap_rows({"fat_to_lose": "none", "muscle_to_build": "0.0 kg"}), [])

    def test_a_trend_is_the_change_without_its_sign(self):
        weights = [helpers.entry("weight", 94.0, d(n), unit="kg") for n in (29, 30, 31)]
        weights += [helpers.entry("weight", 91.0, d(n), unit="kg") for n in (1, 2)]
        rows = {r["id"]: r for r in self.brief(weights + [helpers.entry("waist", 92.0, d(3))])["to_account"]}
        self.assertEqual((rows["trend_weight"]["kind"], rows["trend_weight"]["value"]), ("trend", "6.6 lb"))

    def test_hrv_under_its_average(self):
        rows = {r["id"]: r for r in self.brief(self.entries())["to_account"]}
        self.assertEqual(rows["hrv_sdnn"]["kind"], "hrv")

    def test_hrv_at_or_over_its_average_is_left_out(self):
        entries = self.entries()[:6] + [helpers.entry("hrv_sdnn", 40.0, d(10), unit="ms")]
        entries += [helpers.entry("hrv_sdnn", 60.0, d(1), unit="ms")]
        self.assertNotIn("hrv_sdnn", [r["id"] for r in self.brief(entries)["to_account"]])

    def test_a_site_between_one_and_two_errors_over_still_counts(self):
        """N-10: its `status` says "at", but it shows a gap, so it is unmet."""
        b = self.brief(self.entries() + [helpers.entry("neck", 41.5, d(3))])
        neck = next(s for s in b["sites"] if s["id"] == "neck")
        self.assertEqual(neck["status"], "at")
        self.assertNotEqual(neck["gap"], "at ideal")
        self.assertIn("neck", [r["id"] for r in b["to_account"]])

    def test_it_is_read_before_the_catalog(self):
        keys = list(self.brief(self.entries()))
        self.assertLess(keys.index("to_account"), keys.index("exercises"))


class FocusAllowedTest(unittest.TestCase):
    """B11: `focus_allowed` means a site a plan can work, and `pct_of_ideal` is carried as a fact."""

    @classmethod
    def setUpClass(cls):
        home = helpers.new_home()
        tape = scenarios.full_tape(scenarios.H74, 0.9, 1)
        helpers.write_index(home, scenarios.mockup() + tape + [helpers.entry("waist", 95.0, d(0))])
        run_coach(home)
        cls.b = read(home, "plan-brief.json")
        cls.sites = {s["id"]: s for s in cls.b["sites"]}

    def test_the_waist_and_the_bone_sites_are_no_focus(self):
        for sid in ("waist", "wrist", "ankle", "arm_span"):
            self.assertFalse(self.sites[sid]["focus_allowed"], sid)

    def test_a_waist_under_its_ideal_is_no_focus_either(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup() + scenarios.full_tape(scenarios.H74, 0.9, 0))
        run_coach(home)
        sites = {s["id"]: s for s in read(home, "plan-brief.json")["sites"]}
        self.assertEqual(sites["waist"]["status"], "under")
        self.assertFalse(sites["waist"]["focus_allowed"])

    def test_a_site_a_plan_can_work_is(self):
        self.assertTrue(self.sites["shoulders"]["focus_allowed"])
        self.assertTrue(self.sites["calf"]["focus_allowed"])

    def test_their_status_is_still_the_fact(self):
        self.assertEqual(self.sites["wrist"]["status"], "under")

    def test_a_plan_cant_focus_on_them(self):
        focus = ["waist", "arm_span", "wrist"]
        reasons = plan.check(valid_plan(self.b, focus=focus), self.b)
        self.assertEqual(sum("not a site a plan can work" in r for r in reasons), 2, reasons)

    def test_the_percent_is_bodys_own_number(self):
        self.assertEqual(self.sites["shoulders"]["pct_of_ideal"], "90%")
        unmeasured = helpers.new_home()
        helpers.write_index(unmeasured, scenarios.mockup())
        run_coach(unmeasured)
        rows = {s["id"]: s for s in read(unmeasured, "plan-brief.json")["sites"]}
        self.assertIsNone(rows["calf"]["pct_of_ideal"])


class WaistNumbersTest(unittest.TestCase):
    """C4: waist first in fact. The summary states the waist and its ideal, as the brief has them."""

    @classmethod
    def setUpClass(cls):
        home = coach_home()
        run_coach(home)
        cls.b = read(home, "plan-brief.json")
        cls.waist = next(s for s in cls.b["sites"] if s["id"] == "waist")

    def reasons(self, summary):
        p = {**valid_plan(self.b), "summary": summary}
        return [r for r in plan.check(p, self.b) if "must state" in r]

    def test_a_summary_with_no_waist_number_is_refused(self):
        got = self.reasons("Lose fat while building muscle.")
        self.assertEqual(len(got), 2, got)
        self.assertIn(self.waist["you"], got[0])
        self.assertIn(self.waist["ideal"], got[1])

    def test_each_number_is_needed(self):
        self.assertEqual(len(self.reasons(f"Lose fat and keep muscle: your waist is {self.waist['you']}.")), 1)

    def test_both_as_written_pass(self):
        self.assertEqual(self.reasons(f"Your waist is {self.waist['you']}, ideal {self.waist['ideal']}. Lose fat."), [])

    def test_a_hold_plan_need_not(self):
        b = {**self.b, "priority": "hold"}
        p = {**valid_plan(b), "focus": ["hold"], "summary": "Keep lifting and keep protein high."}
        self.assertEqual([r for r in plan.check(p, b) if "must state" in r], [])

    def test_an_unmeasured_waist_asks_for_nothing(self):
        sites = [{**s, "you": None} if s["id"] == "waist" else s for s in self.b["sites"]]
        self.assertEqual(plan_index.check_waist_numbers("Lose fat.", {**self.b, "sites": sites}), [])


class KidneyEverywhereTest(unittest.TestCase):
    """C6: under the cap the rule reads every field and any gram figure, and "high protein" in words."""

    @classmethod
    def setUpClass(cls):
        home = coach_home()
        add(home, [egfr(55, 3)])
        run_coach(home)
        cls.b = read(home, "plan-brief.json")
        cls.cap = cls.b["nutrition"]["protein_g_per_day"]["high"]

    def refused(self, why=None, **over):
        reasons = plan.check(valid_plan(self.b, **over), self.b)
        self.assertTrue(any("kidney cap" in r for r in reasons), (over, reasons))

    def test_a_gram_figure_with_no_word_protein(self):
        self.refused(food=f"Aim for {self.cap + 50} g a day; eat a little under your daily energy use.")

    def test_after_a_semicolon(self):
        self.refused(food=f"Protein first; {self.cap + 50} g a day. Eat a little under your energy use.")

    def test_the_days_total_from_a_per_meal_figure(self):
        """Round 28, review #13: 75 g at each of 4 meals is 300 g a day."""
        self.refused(food="Protein 75 g at each of 4 meals. Eat a little under your daily energy use.")

    def test_shakes_and_protein_by_the_pound(self):
        """Round 28, review #13 and round 24 C11."""
        for habit in ("Three protein shakes a day", "Have a shake each day after lifting", "Eat a gram per pound"):
            with self.subTest(habit=habit):
                self.refused(habits=[habit])

    def test_a_per_meal_split_within_the_cap_passes(self):
        day = self.b["nutrition"]["protein_g_per_day"]["text"]
        food = f"Protein {day}, about 25 g a meal across 3 meals. Eat a little under your daily energy use."
        got = plan.check(valid_plan(self.b, food=food), self.b)
        self.assertFalse(any("kidney cap" in r for r in got), got)

    def test_in_an_exercise_line_and_a_session_name(self):
        day = [{"name": f"Day 1: protein {self.cap + 50} g after", "exercises": [exercise()]}]
        self.refused(sessions=day)
        self.refused(sessions=one_day(exercise(workaround=f"protein {self.cap + 50} g after this lift")))

    def test_a_hyphen_before_the_unit(self):
        self.refused(food=f"A {self.cap + 50}-gram protein shake. Eat a little under your energy use.")
        # read as a figure by the gram rule itself: another rule refusing the shake left it untested (round 36)
        found = plan.GRAMS.search(f"a {self.cap + 50}-gram serving")
        self.assertEqual(found.group(1) if found else None, f"{self.cap + 50}")

    def test_in_words(self):
        for line in (
            "high protein",
            "high-protein",
            "more protein",
            "extra protein",
            "protein-rich",
            "double your protein",
            "twice the protein",
            "plenty of protein",
            "lots of protein",
            "up your protein",
        ):
            self.refused(food=f"Eat {line}, a little under your energy use.")

    def test_the_cap_itself_passes(self):
        text = self.b["nutrition"]["protein_g_per_day"]["text"]
        food = f"Protein {text}; eat a little under your energy use." + calorie_line(self.b)
        self.assertEqual(plan.check(valid_plan(self.b, food=food), self.b), [])

    def test_no_cap_no_rule(self):
        home = coach_home()
        run_coach(home)
        b = read(home, "plan-brief.json")
        food = f"Protein {protein_text(b)}, high protein; eat a little under your energy use." + calorie_line(b)
        self.assertEqual(plan.check(valid_plan(b, food=food), b), [])


class WordRulesRunTest(unittest.TestCase):
    """The word rules reach plan-check, each from a line that passes every other rule."""

    @classmethod
    def setUpClass(cls):
        home = coach_home()
        run_coach(home)
        cls.b = read(home, "plan-brief.json")

    def refused(self, habit, why):
        reasons = plan.check(valid_plan(self.b, habits=[habit]), self.b)
        self.assertTrue(any(why in r for r in reasons), (habit, reasons))

    def test_a_promise(self):
        self.refused("Vitruvian will remind you.", "promises a reminder")

    def test_shrink(self):
        self.refused("Shrink your hips.", "never tell the user to shrink")

    def test_an_over_site(self):
        self.refused("Grow your hips.", "never tell the user to grow it")

    def test_a_negated_rule(self):
        food = f"Protein {protein_text(self.b)}; eat far under your daily energy use."
        reasons = plan.check(valid_plan(self.b, food=food), self.b)
        self.assertTrue(any("never far under" in r for r in reasons), reasons)


if __name__ == "__main__":
    unittest.main()
