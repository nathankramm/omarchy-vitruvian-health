"""Doctor lines beside the plan (D177, decision 7): the brief carries them, Vitruvian paints them
live, and a plan may not argue with one. The Checked line claims only what is true, and a failure
reaches the agent only for the plan.json it read."""

import json
import os
import time
import unittest

import helpers
import scenarios
from scenarios import d
from test_coach import (
    HOME_GYM,
    check,
    coach_home,
    exercise,
    profile_save,
    read,
    ready_home,
    run_coach,
    save_profile,
    valid_plan,
)
from test_daily_ideals import days
from test_notes import bp
from vitruvian import brief, daily, notes, plan, read_yourself, verbs_coach
from vitruvian.store import Store

HIGH_BP = bp(1, 136, 86) + bp(3, 134, 85) + bp(6, 133, 84) + bp(9, 135, 86)
LOW_HEART_RATE = days("resting_hr", [28] * 30)
LONG_SLEEP = days("sleep_total", [550] * 30)


def add(home, entries):
    with open(os.path.join(home, "index.jsonl"), "a", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e, sort_keys=True) + "\n")


def planned(entries=()):
    """A record with these readings added, its brief written, and a plan that says nothing of them."""
    home = coach_home()
    add(home, entries)
    run_coach(home)
    return home, read(home, "plan-brief.json")


def maintain_home():
    """6'2", down 6% in 7 months and at the ideal body fat: the weight note is active."""
    home = helpers.new_home()
    entries = scenarios.height_only() + [helpers.entry("weight", 100.0, d(200))]
    entries += scenarios.weights({0: 94.0, 1: 94.0, 2: 94.0})
    entries += [helpers.entry("body_fat_pct", 13.5, d(3), "document"), helpers.entry("waist", 82.0, d(2))]
    helpers.write_index(home, entries)
    return home


def card(home):
    return helpers.run(home, "card")[0]


# an old waist never holds Make a plan back: the line under it says so, then "Start check-in ›" (round 63, amends D178)
SHARPEN = ". A check-in would sharpen this plan"


class BriefTest(unittest.TestCase):
    def test_the_brief_is_format_8(self):
        self.assertEqual(brief.FORMAT, 8)

    def test_no_note_no_line(self):
        _, b = planned()
        self.assertEqual(b["health_notes"], [])

    def test_blood_pressure(self):
        _, b = planned(HIGH_BP)
        self.assertEqual(b["health_notes"], [{"id": "blood_pressure", "text": notes.BP_NOTE}])

    def test_resting_heart_rate(self):
        _, b = planned(LOW_HEART_RATE)
        self.assertEqual(b["health_notes"], [{"id": "resting_hr", "text": daily.DOCTOR}])

    def test_weight_loss(self):
        home = maintain_home()
        run_coach(home)
        lines = read(home, "plan-brief.json")["health_notes"]
        self.assertEqual(lines, [{"id": "weight_loss", "text": notes.WEIGHT_NOTE}])

    def test_the_card_and_the_brief_hold_one_list_in_healths_order(self):
        home, b = planned(HIGH_BP + LOW_HEART_RATE)
        c = card(home)
        self.assertEqual([n["text"] for n in b["health_notes"]], c["health"]["notes"])
        self.assertEqual([n["id"] for n in b["health_notes"]], ["blood_pressure", "resting_hr"])

    def test_the_sleep_flag_is_neutral_and_stays_out(self):
        _, b = planned(LONG_SLEEP)
        self.assertEqual(b["health_notes"], [])


class ContradictionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bp_home, cls.bp_brief = planned(HIGH_BP)
        cls.heart_home, cls.heart_brief = planned(LOW_HEART_RATE)
        cls.sleep_home, cls.sleep_brief = planned(LONG_SLEEP)
        cls.clear_home, cls.clear_brief = planned()
        cls.weight_brief = {
            **cls.clear_brief,
            "health_notes": [{"id": "weight_loss", "text": notes.WEIGHT_NOTE}],
        }

    def refused(self, b, habit, why=""):
        reasons = plan.check(valid_plan(b, habits=[habit]), b)
        self.assertTrue(any(why in r for r in reasons), (habit, reasons))

    def passes(self, b, habit):
        self.assertEqual(plan.check(valid_plan(b, habits=[habit]), b), [], habit)

    def test_a_plan_that_says_nothing_of_the_note_passes(self):
        for b in (self.bp_brief, self.heart_brief, self.weight_brief, self.sleep_brief):
            self.assertEqual(plan.check(valid_plan(b), b), [])

    def test_blood_pressure_is_never_called_fine(self):
        for line in (
            "Your blood pressure is fine.",
            "Your blood pressure looks normal.",
            "Blood pressure is under control.",
        ):
            self.refused(self.bp_brief, line, "blood pressure note")

    def test_no_reason_to_see_a_doctor(self):
        for line in (
            "No need to see a doctor.",
            "Skip the doctor for now.",
            "You don't need to see a doctor.",
            "Train instead of seeing a doctor.",
            "This is nothing to worry about.",
            "There is no cause for concern.",
            "It is not a concern.",
        ):
            self.refused(self.bp_brief, line, "contradicts")

    def test_the_weight_note(self):
        for line in ("Keep losing weight.", "Your weight is fine.", "Lose more weight.", "Keep dropping weight."):
            self.refused(self.weight_brief, line, "weight loss note")

    def test_faster_reads_only_a_clause_about_losing(self):
        """The owner's rule: "faster" with weight, loss, fat or the scale in its clause, either way round."""
        for line in (
            "Lose fat faster.",
            "Faster fat loss.",
            "The weight comes off faster.",
            "Faster weight loss.",
            "Watch the scale drop faster.",
            "Lift to lose fat faster.",
        ):
            self.refused(self.weight_brief, line, "weight loss note")

    def test_a_form_cue_with_faster_passes(self):
        for line in (
            "Move faster on the way up.",
            "Move the weight faster on the way up.",
            "Pick a weight you can move faster.",
            "Walk faster on the last lap.",
        ):
            self.passes(self.weight_brief, line)

    def test_the_heart_rate_note(self):
        self.refused(self.heart_brief, "Your resting heart rate is great.", "resting hr note")

    def test_only_an_active_note_binds(self):
        self.passes(self.clear_brief, "Your blood pressure is fine.")
        self.passes(self.clear_brief, "This is nothing to worry about.")

    def test_every_field_is_read(self):
        fine = "Your blood pressure is fine."
        day = [{"name": fine, "exercises": [exercise(workaround=fine)]}]
        for over in (
            {"summary": f"Lose fat and keep muscle. {fine}"},
            {"food": f"Eat a little under your daily energy use. {fine}"},
            {"sessions": day},
        ):
            reasons = plan.check(valid_plan(self.bp_brief, **over), self.bp_brief)
            self.assertTrue(any("blood pressure note" in r for r in reasons), (over, reasons))

    def test_a_fair_line_passes_with_the_note_active(self):
        """5-review item 4: "is a good reason" says nothing about the reading."""
        for line in (
            "Your blood pressure is a good reason to keep walking.",
            "Your blood pressure is a great place to start.",
            "Your blood pressure coming down is good news.",
            "A walk is good for your blood pressure.",
        ):
            self.passes(self.bp_brief, line)

    def test_a_long_sleep_is_never_cut(self):
        for line in ("Cut your sleep to 7 h a night.", "Sleep less.", "You get too much sleep."):
            self.refused(self.sleep_brief, line, "never a reason to cut it")

    def test_sleep_may_be_cut_only_when_no_flag_is_up(self):
        self.passes(self.clear_brief, "Sleep less on rest days.")

    def test_no_hrv_target_number(self):
        self.refused(self.clear_brief, "Keep your HRV above 49 ms.", "HRV has no target")


class PaintedTest(unittest.TestCase):
    """U6: the tab reads the note live, whatever the plan was written against."""

    def test_a_note_shows_on_an_older_plan_and_leaves_when_it_clears(self):
        home, b = planned()
        out, code = check(home, valid_plan(b))
        self.assertEqual(code, 0, out)
        self.assertEqual(card(home)["plan"]["health_notes"], [])
        add(home, HIGH_BP)
        self.assertEqual(card(home)["plan"]["health_notes"], [notes.BP_NOTE])
        later = helpers.run(home, "card", today=d(-30))[0]
        self.assertEqual(later["plan"]["health_notes"], [])

    def test_the_text_equals_the_cards(self):
        home, b = planned(HIGH_BP + LOW_HEART_RATE)
        check(home, valid_plan(b))
        c = card(home)
        self.assertEqual(c["plan"]["health_notes"], c["health"]["notes"])

    def test_the_weight_note_is_painted_too(self):
        home = maintain_home()
        c = card(home)
        self.assertEqual(c["plan"]["health_notes"], [notes.WEIGHT_NOTE])
        self.assertEqual(c["body"]["notes"], [notes.WEIGHT_NOTE])

    def test_the_lines_never_enter_the_accepted_plan(self):
        home, b = planned(HIGH_BP)
        check(home, valid_plan(b))
        saved = read(home, os.path.join("plans", f"{scenarios.TODAY.isoformat()}.json"))
        self.assertNotIn("health_notes", saved)


class SkillTest(unittest.TestCase):
    """S3, 5-review item 7: Vitruvian paints the lines, so the skill must stop asking for them."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(helpers.REPO, "agents", "skills", "vitruvian-coach", "SKILL.md"), encoding="utf-8") as f:
            cls.skill = " ".join(f.read().split())

    def test_nothing_asks_the_agent_to_repeat_a_line(self):
        for line in ("repeat it with its exact wording", "repeat the line once"):
            self.assertNotIn(line, self.skill)

    def test_it_says_vitruvian_paints_them_and_never_to_argue(self):
        self.assertIn("Vitruvian paints the lines in `health_notes`", self.skill)
        self.assertIn("never repeat them in the plan", self.skill)
        self.assertIn("Never contradict a health note", self.skill)

    def test_a_doctor_line_is_not_a_stop(self):
        self.assertIn("is not a stop flag: the plan still runs", self.skill)

    def test_the_kidney_line_goes_to_the_terminal_not_the_plan(self):
        self.assertIn("tell the user in the terminal, in your own words", self.skill)

    def test_no_legend_is_promised(self):
        """Decision (a): Vitruvian paints no line on rep ranges."""
        self.assertNotIn("a line on rep ranges", self.skill)


class PaintedInTheWindowTest(unittest.TestCase):
    def test_the_lines_sit_in_the_setup_block_outside_the_agents_words(self):
        """The doctor lines are Vitruvian's, never under the agent's words (D177); since round 37 they sit in the setup
        block, above its rule and the plan's body (D352, the owner 2026-11-17: any notice sits in the setup block), and
        since round 40 with Vitruvian's other lines on the plan, under "Written by your agent" none of them (H2)."""
        with open(os.path.join(helpers.REPO, "qml", "views", "Plan.qml"), encoding="utf-8") as f:
            qml = f.read()
        header = qml.split("id: header", 1)[1].split('objectName: "stop-doctor"', 1)[0]
        self.assertIn("root.plan.health_notes", header)
        self.assertLess(qml.index("root.plan.health_notes"), qml.index('"plan-body"'))
        sections = qml.split("component Sections: Column {", 1)[1].split("\n    // ---- every row", 1)[0]
        self.assertIn('text: "Summary"', sections)
        for own in ("health_notes", "checked", "not_checked", "read_yourself", "protein_note"):
            self.assertNotIn(own, sections)

    def test_an_empty_checked_line_takes_no_room(self):
        """Round 20: it shows only with a claim to show. Round 66: one text, its claims set apart by the engine's "; "
        (test_checked_apart), no longer a line of pieces whose dot a wrap dropped."""
        with open(os.path.join(helpers.REPO, "qml", "views", "Plan.qml"), encoding="utf-8") as f:
            qml = f.read()
        line = qml.split("text: root.content !== null ? root.content.checked", 1)[0].rsplit("{", 1)
        self.assertTrue(line[0].endswith("VText "), line[0][-40:])
        self.assertIn('root.content.checked !== ""', line[1])


class CheckedLineTest(unittest.TestCase):
    """U4: under a stop or a changed setup nothing was checked against what shows now."""

    def test_a_plain_plan_keeps_the_line(self):
        home, b = ready_home()
        out, code = check(home, valid_plan(b))
        self.assertEqual((code, out["checked"]), (0, plan.CHECKED_LINE))
        self.assertEqual(card(home)["plan"]["checked"], plan.CHECKED_LINE)

    def test_a_stop_claims_nothing(self):
        home = coach_home()
        add(home, bp(1, 188, 124))
        run_coach(home)
        b = read(home, "plan-brief.json")
        stop = {"format": plan.FORMAT, "brief_id": b["brief_id"], "focus": [], "sessions": [], "habits": []}
        out, code = check(home, {**stop, "food": "", "summary": plan.DOCTOR})
        self.assertEqual((code, out["checked"]), (0, ""))
        self.assertEqual(card(home)["plan"]["checked"], "")

    def test_a_changed_setup_claims_nothing(self):
        home, b = ready_home()
        check(home, valid_plan(b))
        out, code = helpers.run(home, "setup-remove", "dumbbells")
        self.assertEqual(code, 0, out)
        self.assertIsNotNone(card(home)["plan"]["setup_changed"])
        self.assertEqual(card(home)["plan"]["checked"], "")

    def test_limits_it_could_not_read_are_named_whole(self):
        home = coach_home()
        save_profile(home, limits="Nothing heavy on bad days.")
        run_coach(home)
        b = read(home, "plan-brief.json")
        self.assertEqual(b["training_profile"]["limit_parts"], [])
        out, code = check(home, valid_plan(b))
        # round 25: it names what it did not read; since D375 every limit is named so, read or not
        named = read_yourself.LEAD.format("Nothing heavy on bad days")
        self.assertEqual((code, out["checked"], out["read_yourself"]), (0, plan.CHECKED_LINE, named))
        self.assertEqual(card(home)["plan"]["checked"], plan.CHECKED_LINE)
        self.assertEqual(card(home)["plan"]["read_yourself"], named)
        self.assertNotIn("limits", plan.CHECKED_LINE)

    def test_no_limits_at_all_keeps_the_whole_line(self):
        home = coach_home()
        save_profile(home, limits="")
        run_coach(home)
        out, code = check(home, valid_plan(read(home, "plan-brief.json")))
        self.assertEqual((code, out["checked"]), (0, plan.CHECKED_LINE))


class LastReasonsTest(unittest.TestCase):
    """5-review item 13: reasons belong to the plan.json they refused."""

    def failed_home(self):
        home, b = ready_home()
        out, code = check(home, valid_plan(b, food=""))
        self.assertEqual(code, 1, out)
        return home, b

    def prompt(self, home):
        """The next Make a plan's prompt, once the job that wrote the failure has ended."""
        os.remove(os.path.join(home, "request.json"))
        return helpers.run(home, "coach")[0]["command"][-1]

    def test_a_refused_plan_reaches_the_rewrite_prompt(self):
        home, _ = self.failed_home()
        self.assertTrue(verbs_coach.last_reasons(Store(home)))

    def test_a_plan_rewritten_since_the_check_has_no_failure_yet(self):
        home, b = self.failed_home()
        path = os.path.join(home, "plan.json")
        later = time.time() + 60
        os.utime(path, (later, later))
        self.assertEqual(verbs_coach.last_reasons(Store(home)), [])
        self.assertIsNone(card(home)["plan"]["failed"])
        self.assertNotIn("failed plan-check", self.prompt(home))

    def test_the_tab_and_the_prompt_agree(self):
        home, _ = self.failed_home()
        self.assertIsNotNone(card(home)["plan"]["failed"])
        self.assertIn("failed plan-check", self.prompt(home))


class BriefShapeTest(unittest.TestCase):
    """5-review item 11: the person before the catalog, and only what a plan needs from the catalog."""

    @classmethod
    def setUpClass(cls):
        cls.home, cls.brief = planned()

    def test_the_catalog_carries_only_what_a_plan_uses(self):
        for row in self.brief["exercises"]:
            self.assertEqual(
                set(row),
                {"id", "name", "kind", "targets", "loads_limit", "isolates_over_ideal", "outdoor", "no_rir"},
                row,
            )

    def test_the_file_reads_in_order(self):
        with open(os.path.join(self.home, "plan-brief.json"), encoding="utf-8") as f:
            keys = list(json.load(f))
        order = ("priority", "stop_flags", "health_notes", "sites", "training_profile", "exercises")
        self.assertEqual([k for k in keys if k in order], list(order))
        self.assertLess(keys.index("priority"), 2)

    def test_the_order_does_not_move_the_id(self):
        shuffled = dict(reversed(list(self.brief.items())))
        self.assertEqual(brief.brief_id(shuffled), self.brief["brief_id"])


class UnitsInThePromptTest(unittest.TestCase):
    """B16: the agent's commands keep the window's units, or plan-check's own brief flips them."""

    def test_make_a_plan_names_the_units(self):
        home, _ = ready_home()
        os.remove(os.path.join(home, "request.json"))
        prompt = helpers.run(home, "--units", "metric", "coach")[0]["command"][-1]
        self.assertIn("--units metric plan-check", prompt)

    def test_a_us_prompt_says_us(self):
        home, _ = ready_home()
        os.remove(os.path.join(home, "request.json"))
        self.assertIn("--units us plan-check", helpers.run(home, "--units", "us", "coach")[0]["command"][-1])

    def test_add_a_document_names_the_units(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, code = helpers.run(home, "--units", "metric", "add-text", "BP 128/82 this morning")
        self.assertEqual(code, 0, out)
        self.assertIn("--units metric proposal-check", out["command"][-1])

    def test_a_metric_check_keeps_a_metric_brief(self):
        home, _ = ready_home()
        os.remove(os.path.join(home, "request.json"))
        helpers.run(home, "--units", "metric", "coach")
        self.assertTrue(read(home, "plan-brief.json")["sites"][0]["ideal"].endswith(" cm"))


class RecordMovedTest(unittest.TestCase):
    """C1, M-01: plan-check compares the brief on disk with the record, on what decides safety."""

    def setUp(self):
        self.home, self.brief = ready_home()
        self.plan = valid_plan(self.brief)

    def refused_for(self, what):
        out, code = check(self.home, self.plan)
        self.assertEqual(code, 1, out)
        self.assertEqual(len(out["reasons"]), 1, out)
        self.assertIn(what, out["reasons"][0])
        self.assertIn("read it again and use its new brief_id", out["reasons"][0])
        self.assertFalse(os.path.isdir(os.path.join(self.home, "plans")), "nothing was accepted")
        return read(self.home, "plan-brief.json")

    def test_a_stop_logged_after_the_brief_is_refused_and_the_brief_rewritten(self):
        add(self.home, bp(0, 188, 124))
        fresh = self.refused_for("a stop flag")
        self.assertEqual([f["id"] for f in fresh["stop_flags"]], ["blood_pressure"])
        self.assertNotEqual(fresh["brief_id"], self.brief["brief_id"])

    def test_the_rewritten_brief_then_takes_the_stop_plan(self):
        add(self.home, bp(0, 188, 124))
        fresh = self.refused_for("a stop flag")
        stop = {"format": plan.FORMAT, "brief_id": fresh["brief_id"], "focus": [], "sessions": [], "habits": []}
        out, code = check(self.home, {**stop, "food": "", "summary": plan.DOCTOR})
        self.assertEqual(code, 0, out)

    def test_a_kidney_result_after_the_brief(self):
        egfr = helpers.entry(
            "egfr", 45.0, d(0), "document", unit="mL/min/1.73m2", orig={"value": "45", "unit": "mL/min/1.73m2"}
        )
        add(self.home, [egfr])
        self.assertTrue(self.refused_for("the kidney cap")["nutrition"]["protein_g_per_day"]["kidney"])

    def test_a_new_priority(self):
        add(self.home, [helpers.entry("waist", 80.0, d(0))])
        self.assertEqual(self.refused_for("the priority")["priority"], "hold")

    def test_a_changed_setup(self):
        out, code = helpers.run(self.home, "setup-remove", "dumbbells")
        self.assertEqual(code, 0, out)
        self.refused_for("Your setup")

    def test_an_edited_brief(self):
        edited = {**self.brief, "stop_flags": []}
        edited["priority"] = "hold"
        with open(os.path.join(self.home, "plan-brief.json"), "w", encoding="utf-8") as f:
            json.dump(edited, f)
        self.assertEqual(self.refused_for("an edit to the file")["priority"], self.brief["priority"])

    def test_an_edit_that_keeps_the_safety_fields_is_still_an_edit(self):
        edited = {**self.brief, "height": "7′0″"}
        with open(os.path.join(self.home, "plan-brief.json"), "w", encoding="utf-8") as f:
            json.dump(edited, f)
        self.refused_for("an edit to the file")

    def test_a_new_day_alone_passes(self):
        with open(os.path.join(self.home, "plan.json"), "w", encoding="utf-8") as f:
            json.dump(self.plan, f)
        out, code = helpers.run(self.home, "plan-check", today=d(-1))
        self.assertEqual(code, 0, out)

    def test_a_new_weigh_in_rewrites_the_brief(self):
        """Round 36 (D342): plan-check holds the plan to the brief rebuilt from the record, its food numbers included,
        so a weigh-in that moves them rewrites the brief and the agent reads it again: the safe direction."""
        add(self.home, [helpers.entry("weight", 97.0, d(0))])
        out, code = check(self.home, self.plan)
        self.assertEqual(code, 1, out)
        self.assertIn("(the food numbers)", out["reasons"][0])

    def test_a_note_rebuilds_the_brief_first(self):
        """Round 33, H4: plan-check holds a plan to every doctor line, so a note the brief lacks rebuilds it."""
        add(self.home, HIGH_BP)
        out, code = check(self.home, self.plan)
        self.assertEqual(code, 1, out)
        self.assertIn("(a health line)", out["reasons"][0])

    def test_a_missing_brief_still_says_so(self):
        os.remove(os.path.join(self.home, "plan-brief.json"))
        out, code = check(self.home, self.plan)
        self.assertEqual(code, 1, out)
        self.assertIn("plan-brief.json is missing or unreadable", out["reasons"][0])


class UnderMeansEnergyTest(unittest.TestCase):
    """5-review item 12: "under" counts only in a clause about energy, both ways."""

    @classmethod
    def setUpClass(cls):
        cls.home, cls.waist = planned()
        cls.hold = {**cls.waist, "priority": "hold"}

    def food_reasons(self, b, food, **over):
        # with fat to lose a figure is required (D190): its own test is in tests/test_plan_intake.py
        return [
            r
            for r in plan.check(valid_plan(b, food=food, **over), b)
            if "food" in r and "per meal" not in r and "fat to lose" not in r
        ]

    def test_blood_pressure_under_is_no_food_rule_under_a_waist_priority(self):
        reasons = self.food_reasons(self.waist, "Protein 150 g. Keep your blood pressure under 120/80.")
        self.assertTrue(any("eat a little under" in r for r in reasons), reasons)

    def test_a_real_under_passes(self):
        high = self.waist["nutrition"]["intake_kcal_per_day"]["high"]
        for food in (
            "Eat a little under your daily energy use.",
            f"Eat a little under your daily energy use, about {high:,} kcal a day.",
            "Stay a little under your calories.",
        ):
            self.assertEqual(self.food_reasons(self.waist, food), [], food)

    def test_blood_pressure_under_is_not_refused_under_hold(self):
        food = "Eat about what holds the weight steady. Keep your blood pressure under 120/80."
        self.assertEqual(self.food_reasons(self.hold, food, focus=["hold"]), [])

    def test_eating_under_is_still_refused_under_hold(self):
        food = "Eat a little under what holds the weight steady."
        reasons = self.food_reasons(self.hold, food, focus=["hold"])
        self.assertTrue(any('must not say "under"' in r for r in reasons), reasons)


class WaistGateTest(unittest.TestCase):
    """Decision (b): Make a plan rests on the waist, so it asks for one that is measured and current.
    Nothing else is gated by age."""

    def waist_home(self, waist_days_ago, other_site_days_ago=None, more=()):
        home = helpers.new_home()
        entries = scenarios.height_only() + scenarios.weights({0: 97.0, 1: 97.0, 2: 97.0})
        entries += [helpers.entry("body_fat_pct", 19.0, d(2), "document")]
        entries += [helpers.entry("waist", 92.0, d(waist_days_ago))]
        if other_site_days_ago is not None:
            entries += [helpers.entry("neck", 41.0, d(other_site_days_ago))]
        helpers.write_index(home, entries + list(more))
        out, code = profile_save(home, HOME_GYM)
        self.assertEqual(code, 0, out)
        return home

    def coach_reason(self, home):
        return card(home)["plan"]["coach"]

    def test_a_waist_older_than_28_days_says_so_and_plans(self):
        home = self.waist_home(29)
        coach = self.coach_reason(home)
        self.assertEqual((coach["enabled"], coach["reason"]), (True, ""))
        self.assertTrue(coach["nudges"], coach)
        self.assertTrue(coach["nudges"][0]["text"].startswith("Your waist is from "), coach)
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 0, out)

    def test_the_line_names_the_waists_day(self):
        home = self.waist_home(29)
        c = card(home)
        self.assertIn({"text": "Check-in overdue since Oct 15", "attention": True}, c["quick"]["lines"])
        self.assertEqual(c["plan"]["coach"]["nudges"][0]["text"], "Your waist is from Oct 1" + SHARPEN)

    def test_the_line_links_to_the_check_in(self):
        """The glossary's form, "… · Start check-in ›", with a link."""
        nudge = self.coach_reason(self.waist_home(29))["nudges"][0]
        self.assertEqual((nudge["link"], nudge["action"]), ("Start check-in \u203a", "checkin"))

    def test_every_gate_carries_its_way_forward(self):
        """D187 (widens D179's one link): a missing waist starts a check-in too; no gate, no link."""
        self.assertEqual(self.coach_reason(self.no_tape_waist())["link"], "Start check-in \u203a")
        self.assertEqual(self.coach_reason(self.waist_home(3))["link"], "")

    def test_the_plan_tab_paints_the_link_and_opens_the_check_in(self):
        with open(os.path.join(helpers.REPO, "qml", "views", "Plan.qml"), encoding="utf-8") as f:
            qml = f.read()
        gate = qml[qml.index('objectName: "coach-gate"') :]
        self.assertIn("root.plan.coach.link", gate[:900])
        self.assertIn("root.coachLink(root.plan.coach.action)", gate[:900])
        link = qml[qml.index("function coachLink") :]
        self.assertIn('root.host.goAfterClick("checkin")', link[:300])
        self.assertIn('root.plan.coach.link === ""', qml[: qml.index('objectName: "coach-gate"')])

    def test_a_waist_28_days_old_is_not_stale(self):
        self.assertTrue(self.coach_reason(self.waist_home(28))["enabled"])

    def test_a_waist_skipped_since_still_says_its_day(self):
        """The waist was skipped at a check-in days ago: its own age still says a check-in would sharpen the plan (round
        37, R27-#25's gate part, superseding D178's exemption; round 63: never a gate)."""
        coach = self.coach_reason(self.waist_home(40, other_site_days_ago=3))
        self.assertEqual(coach["enabled"], True)
        self.assertTrue(coach["nudges"], coach)
        self.assertTrue(coach["nudges"][0]["text"].startswith("Your waist is from "), coach)

    def test_a_stop_flag_is_never_gated(self):
        """D122: under a stop the plan is only the doctor line, whatever the waist's age."""
        home = self.waist_home(40, more=bp(1, 188, 124))
        self.assertTrue(self.coach_reason(home)["enabled"])

    def test_nothing_else_is_gated_by_age(self):
        old = [helpers.entry("pushups", 30.0, d(400), unit="count")]
        lab = helpers.entry("ldl_c", 112.0, d(500), "document", unit="mg/dL", orig={"value": "112", "unit": "mg/dL"})
        home = self.waist_home(3, more=old + [lab])
        self.assertTrue(self.coach_reason(home)["enabled"])

    def test_no_waist_on_the_tape_is_the_same_gate(self):
        """Q11, K7: a DEXA and a weigh-in make gaps but no waist, and waist first needs one."""
        home = helpers.new_home()
        entries = scenarios.height_only() + scenarios.weights({0: 97.0})
        helpers.write_index(home, entries + [helpers.entry("body_fat_pct", 19.0, d(2), "document")])
        self.assertEqual(self.coach_reason(home)["reason"], "Make a plan waits for a weigh-in and a waist measurement.")
        out, code = helpers.run(home, "coach")
        self.assertEqual((code, out["error"]), (1, verbs_coach.NEEDS_WAIST))

    def test_one_line_at_a_time(self):
        """D175: the gate's line stands alone; "No plan yet" is for a record that can have one, an old waist too."""
        self.assertEqual(card(self.no_tape_waist())["plan"]["text"], "")
        self.assertTrue(card(self.waist_home(29))["plan"]["text"].startswith("No plan yet."))

    def no_tape_waist(self):
        home = helpers.new_home()
        entries = scenarios.height_only() + scenarios.weights({0: 97.0})
        helpers.write_index(home, entries + [helpers.entry("body_fat_pct", 19.0, d(2), "document")])
        return home


if __name__ == "__main__":
    unittest.main()
