"""Round 65 (the owner: "a prompt shows only when acting on it would change something"): the Plan tab asks for a
rewrite only when a plan written now would come out different. A weigh-in, a night of sleep data or a removed entry
leaves the plan unflagged and checked; a cut that ends or starts, a doctor line that appears or clears, the kidney cap,
a focus site past its own measuring error, the waist 1 in and the 7-day average weight 5% each flag it with its own
sentence; a focus site on the line where it counts as under never flips the plan back and forth. Every value is
synthetic."""

import datetime as dt
import json
import os
import unittest

import helpers
import scenarios
from test_coach import coach_home, exercise, one_day, save_profile, valid_plan
from vitruvian import card, store

DAY = "2026-10-30"
TOMORROW = "2026-10-31"
CHECKED = "Checked by Vitruvian"


# the waist, then both sites under their ideal: a focus with no room, each site with an exercise that targets it
FULL_FOCUS = ["waist", "shoulders", "chest"]
FOCUS_DAY = one_day(
    exercise(),
    exercise("db_one_arm_row", "One-arm dumbbell row"),
    exercise("db_floor_press", "Dumbbell floor press"),
)


def accepted(home, focus=None):
    """The plan accepted through plan-check; with `focus`, a full one, and no Limits for its exercises to load."""
    b = save_profile(home, limits="") if focus else save_profile(home)
    over = {"focus": focus, "sessions": FOCUS_DAY} if focus else {}
    with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
        json.dump(valid_plan(b, **over), f)
    out, code = helpers.run(home, "plan-check")
    assert code == 0, out
    return home


def add(home, entries):
    """Entries recorded after the plan was accepted, as anything a person adds after it is."""
    with open(os.path.join(home, "index.jsonl"), "a", encoding="utf-8") as f:
        for e in helpers.after_plan(home, entries):
            f.write(json.dumps(e) + "\n")


def plan_card(home, today=TOMORROW):
    out, code = helpers.run(home, "card", today=today)
    assert code == 0, out
    return out["plan"]


def tape_now(home):
    """{site: (you_cm, ideal_cm)} as the engine reads the record on DAY."""
    day = dt.date.fromisoformat(DAY)
    now = dt.datetime.combine(day, dt.time(12, 0)).astimezone()
    v = card.View(store.Store(home), dict(os.environ), "us", day, now)
    return {r["id"]: (r["you_cm"], r["ideal_cm"]) for r in v.body["tape"]}


def site(sid, cm):
    return helpers.entry(sid, round(cm, 2), TOMORROW)


def index(home):
    with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def quiet(test, shown):
    """Unflagged and checked: no rewrite line, the Checked line, and no Not checked line about the numbers."""
    test.assertEqual(shown["state"], "active", shown.get("failed"))
    test.assertIsNone(shown["setup_changed"])
    test.assertTrue(shown["checked"].startswith(CHECKED), shown["checked"])
    test.assertNotIn("numbers", shown["not_checked"])


def flagged(test, shown, sentence):
    """The plan's rewrite line names `sentence`, shown over the plan or, when the plan fails now, in its place."""
    if shown["state"] == "failed":
        test.assertTrue(shown["failed"]["text"].startswith(sentence), shown["failed"])
        test.assertEqual(shown["failed"]["link"], "Rewrite plan ›")
        return
    test.assertEqual(shown["setup_changed"], {"text": sentence, "link": "Rewrite plan ›"})


class NothingThatChangesAPlanTest(unittest.TestCase):
    def setUp(self):
        self.home = accepted(coach_home())

    def test_the_plan_as_accepted(self):
        quiet(self, plan_card(self.home))

    def test_a_weigh_in(self):
        add(self.home, [helpers.entry("weight", 97.0, TOMORROW, "quick")])
        quiet(self, plan_card(self.home))

    def test_a_weigh_in_that_moves_the_intake_range_drops_only_the_figures(self):
        """3.8% up moves the intake range past the plan's calorie figure: the plan stays, unflagged, and the Checked
        line claims only what is true today."""
        add(self.home, [helpers.entry("weight", 101.0, TOMORROW, "quick")])
        shown = plan_card(self.home)
        quiet(self, shown)
        self.assertNotIn("figures", shown["checked"])

    def test_a_night_of_sleep_data(self):
        nights = [helpers.entry("sleep_total", 7.2, TOMORROW, "apple", unit="h")]
        nights += [helpers.entry("resting_hr", 58, TOMORROW, "apple", unit="bpm")]
        add(self.home, nights)
        quiet(self, plan_card(self.home))

    def test_a_removed_entry(self):
        neck = next(e for e in index(self.home) if e["metric"] == "neck")
        add(self.home, [helpers.entry("neck", neck["value"], neck["date"], supersedes=neck["id"], void=True)])
        quiet(self, plan_card(self.home))

    def test_the_waist_just_under_1_in(self):
        you, _ = tape_now(self.home)["waist"]
        add(self.home, [site("waist", you - 2.4)])
        quiet(self, plan_card(self.home))

    def test_the_weight_just_under_5_percent(self):
        add(self.home, [helpers.entry("weight", 97.34 * 1.045, TOMORROW, "quick")])
        quiet(self, plan_card(self.home))


class EachTriggerTest(unittest.TestCase):
    def setUp(self):
        self.home = accepted(coach_home(), FULL_FOCUS)
        self.tape = tape_now(self.home)

    def test_the_waist_moved_1_in(self):
        you, _ = self.tape["waist"]
        add(self.home, [site("waist", you - 2.6)])
        flagged(self, plan_card(self.home), "Your waist moved 1.0 in since this plan")

    def test_the_weight_moved_5_percent(self):
        add(self.home, [helpers.entry("weight", 97.34 * 1.06, TOMORROW, "quick")])
        flagged(self, plan_card(self.home), "Your weight moved 12.9 lb since this plan")

    def test_the_7_day_average_names_itself(self):
        days = ("2026-10-31", "2026-11-01", "2026-11-02")
        # with his weigh-in of Oct 30 the 7-day average is 6% over it
        add(self.home, [helpers.entry("weight", 97.34 * 1.08, day, "quick") for day in days])
        shown = plan_card(self.home, today="2026-11-02")
        flagged(self, shown, "Your 7-day average weight moved 12.9 lb since this plan")

    def test_the_ideal_waist_reached(self):
        _, ideal = self.tape["waist"]
        add(self.home, [site("waist", ideal - 0.5)])
        flagged(self, plan_card(self.home), "You reached your ideal waist: this plan still has a cut")

    def test_a_waist_within_its_error_of_its_ideal_reached_it(self):
        _, ideal = self.tape["waist"]
        # over its ideal, so no lean hold, but inside its own measuring error (1.2 cm): Body says "at ideal"
        add(self.home, [site("waist", ideal + 0.8)])
        flagged(self, plan_card(self.home), "You reached your ideal waist: this plan still has a cut")

    def test_the_waist_near_its_ideal(self):
        _, ideal = self.tape["waist"]
        # past its own measuring error (1.2 cm), where Body says "at ideal", and inside twice it: the priority's line
        add(self.home, [site("waist", ideal + 1.8)])
        flagged(self, plan_card(self.home), "Your waist is near its ideal now: this plan still has a cut")

    def test_a_doctor_line_appears(self):
        days = ("2026-10-27", "2026-10-28", "2026-10-29", "2026-10-31")
        bp = [
            helpers.entry(m, v, d, "quick", unit="mmHg")
            for d in days
            for m, v in (("bp_systolic", 136), ("bp_diastolic", 84))
        ]
        add(self.home, bp)
        flagged(self, plan_card(self.home), "Since this plan, your 14-day average blood pressure is 130/80 or more")

    def test_the_kidney_cap_appears(self):
        add(self.home, [helpers.entry("egfr", 52, TOMORROW, "document", unit="mL/min/1.73m2")])
        flagged(self, plan_card(self.home), "Since this plan, your eGFR is under 60, which caps your protein")

    def test_a_focus_site_reached_its_ideal(self):
        _, ideal = self.tape["shoulders"]
        add(self.home, [site("shoulders", ideal + 0.2)])
        flagged(self, plan_card(self.home), "Your shoulders reached their ideal: this plan still works on them")

    def test_a_site_past_a_focus_site_by_a_full_error(self):
        _, ideal = self.tape["biceps_flexed"]
        add(self.home, [site("biceps_flexed", ideal - 3.5)])
        flagged(
            self, plan_card(self.home), "Your flexed biceps are under their ideal now: this plan doesn't work on them"
        )


def own_home(waist_cm, body_fat=20.0, bp=()):
    """170 cm and 100 kg, his waist and his body fat as given: a home with nothing else measured."""
    home = helpers.new_home()
    entries = [
        helpers.entry("height", 170, "2026-10-01", unit="cm"),
        helpers.entry("weight", 100, "2026-10-28", unit="kg"),
        helpers.entry("waist", waist_cm, "2026-10-28", unit="cm"),
        helpers.entry("body_fat_pct", body_fat, "2026-10-28", source="checkin", unit="%"),
    ]
    helpers.write_index(home, entries + list(bp))
    return accepted(home)


def pressures(days, systolic, diastolic):
    return [
        helpers.entry(metric, value, day, "quick", unit="mmHg")
        for day in days
        for metric, value in (("bp_systolic", systolic), ("bp_diastolic", diastolic))
    ]


class MoreTriggersTest(unittest.TestCase):
    def test_a_cut_that_begins(self):
        """His waist at 0.98 of its ideal holds his weight; at 1.08 a plan would cut."""
        ideal = 0.445 * 170
        home = own_home(ideal * 0.98)
        add(home, [helpers.entry("waist", round(ideal * 1.08, 2), TOMORROW, unit="cm")])
        flagged(self, plan_card(home), "Your waist is over its ideal again: this plan has no cut")

    def test_no_fat_to_lose(self):
        """A scan at 13.51% (a few grams over his 13.5%): the waist still leads, and the fat to lose reads "none"."""
        home = own_home(100)
        add(home, [helpers.entry("body_fat_pct", 13.51, TOMORROW, source="checkin", unit="%")])
        flagged(self, plan_card(home), "You have no fat to lose now: this plan still has a cut")

    def test_a_doctor_line_that_clears(self):
        high = pressures(("2026-10-25", "2026-10-26", "2026-10-27", "2026-10-28"), 138, 86)
        home = own_home(100, bp=high)
        low = pressures(("2026-10-29", "2026-10-31", "2026-11-01", "2026-11-02", "2026-11-03"), 108, 68)
        low += pressures(("2026-11-04", "2026-11-05", "2026-11-06", "2026-11-07"), 108, 68)
        add(home, low)
        shown = plan_card(home, today="2026-11-07")
        flagged(self, shown, "Since this plan, your 14-day average blood pressure is under 130/80")

    def test_a_site_just_past_the_line_joins_no_focus(self):
        """Room in the focus (the waist alone) and the biceps 1.5 errors under their ideal: past the line where a site
        counts as under, inside the one error more a new site needs."""
        home = accepted(coach_home())
        _, ideal = tape_now(home)["biceps_flexed"]
        add(home, [site("biceps_flexed", ideal - 0.6 * 1.5)])
        quiet(self, plan_card(home))


class TheMarginTest(unittest.TestCase):
    """A focus site on the line where it counts as under its ideal (one ANSUR error) flips no plan: plan-check alone
    would refuse its focus one side of the line and pass it the other."""

    def setUp(self):
        self.home = accepted(coach_home(), FULL_FOCUS)
        self.tape = tape_now(self.home)

    def test_back_and_forth_across_the_line(self):
        _, ideal = self.tape["shoulders"]
        add(self.home, [site("shoulders", ideal - 1.2 * 0.9)])
        quiet(self, plan_card(self.home))
        later = helpers.entry("shoulders", round(ideal - 1.2 * 1.1, 2), "2026-11-01")
        add(self.home, [later])
        quiet(self, plan_card(self.home, today="2026-11-01"))

    def test_a_site_within_an_error_of_a_focus_site(self):
        chest_you, chest_ideal = self.tape["chest"]
        _, ideal = self.tape["biceps_flexed"]
        chest_errors = (chest_ideal - chest_you) / 1.4
        biceps_cm = ideal - 0.6 * (chest_errors + 0.5)
        add(self.home, [site("biceps_flexed", biceps_cm)])
        quiet(self, plan_card(self.home))


class TheDefinitionTest(unittest.TestCase):
    def test_definitions_name_every_trigger(self):
        home = accepted(coach_home())
        out, code = helpers.run(home, "card", today=DAY)
        self.assertEqual(code, 0, out)
        rows = [r["text"] for r in out["reference"]["terms"]["rows"]]
        said = next((t for t in rows if t.startswith("Rewrite plan:")), "")
        for part in ("a cut starts or ends", "5% or more", "1 in or more", "Your setup changes", "passes"):
            self.assertIn(part, said)

    def test_the_thresholds_live_in_the_engine(self):
        from vitruvian import plan_flags  # named here, so the rest of this module runs on a tree from before it

        self.assertEqual((plan_flags.WEIGHT_MOVE, plan_flags.WAIST_MOVE_CM["metric"]), (0.05, 2.5))


class TheSafetyNetTest(unittest.TestCase):
    """A plan that no longer passes the check shows nothing of itself, and its line says why: what moved, or whether
    the record of its own day still passes it."""

    def test_a_trigger_names_why(self):
        home = accepted(coach_home())
        add(home, [helpers.entry("egfr", 52, TOMORROW, "document", unit="mL/min/1.73m2")])
        shown = plan_card(home)
        self.assertEqual(shown["state"], "failed")
        said = "Since this plan, your eGFR is under 60, which caps your protein."
        self.assertEqual(shown["failed"]["text"], f"{said} Your plan doesn't pass Vitruvian's check now.")

    def test_numbers_that_moved_with_no_trigger(self):
        """The biceps went from their ideal to over it: the curl the plan has now isolates a site over its ideal, which
        plan-check refuses, though no trigger moved and the record of its own day passes it."""
        home = helpers.new_home()
        tape = [e for e in scenarios.full_tape(scenarios.H74, 1.04, 2) if e["metric"] != "biceps_flexed"]
        tape += [e for e in scenarios.full_tape(scenarios.H74, 1.0, 2) if e["metric"] == "biceps_flexed"]
        helpers.write_index(home, scenarios.mockup() + tape)
        b = save_profile(home, limits="")
        with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
            json.dump(valid_plan(b, sessions=one_day(exercise(), exercise("db_curl", "Dumbbell curl"))), f)
        out, code = helpers.run(home, "plan-check")
        self.assertEqual(code, 0, out)
        _, ideal = tape_now(home)["biceps_flexed"]
        add(home, [site("biceps_flexed", ideal * 1.04)])
        shown = plan_card(home)
        self.assertEqual(shown["state"], "failed")
        self.assertEqual(shown["failed"]["text"], "Your plan doesn't pass Vitruvian's check with your numbers now.")

    def test_a_file_written_into_plans(self):
        home = accepted(coach_home())
        folder = os.path.join(home, "plans")
        path = os.path.join(folder, sorted(os.listdir(folder))[-1])
        with open(path, encoding="utf-8") as f:
            p = json.load(f)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({**p, "food": "About 800 kcal a day."}, f)
        shown = plan_card(home)
        self.assertEqual(shown["failed"]["text"], "Your plan doesn't pass this version of Vitruvian's check.")


class DaysPassingTest(unittest.TestCase):
    """Round 30, G-6: with nothing entered since the plan, the 7-day average emptying into the latest weight flips
    nothing."""

    def test_nothing_entered(self):
        home = accepted(coach_home())
        quiet(self, plan_card(home, today="2026-11-20"))

    def test_a_blood_pressure_line_that_ages_out(self):
        """Accepted under a 14-day average of 138/86; three weeks on, with nothing entered, no reading is left in the
        window: the line cleared by the calendar alone, never "under 130/80"."""
        high = pressures(("2026-10-25", "2026-10-26", "2026-10-27", "2026-10-28"), 138, 86)
        home = own_home(100, bp=high)
        quiet(self, plan_card(home, today="2026-11-20"))


class APlanWithNoTimeTest(unittest.TestCase):
    """A plan whose accepted_at is a bare day (a hand-made or damaged plans/ file) has no record as it stood: nothing
    is compared, so a weigh-in after it flags nothing (round 65's mutant run: no other suite reached this)."""

    def test_a_weigh_in_after_a_plan_saved_with_only_its_day(self):
        home = accepted(coach_home())
        folder = os.path.join(home, "plans")
        name = sorted(n for n in os.listdir(folder) if n.endswith(".json"))[-1]
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            saved = json.load(f)
        saved["accepted_at"] = saved["start_date"]
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            json.dump(saved, f)
        add(home, [helpers.entry("weight", 97.0, TOMORROW, "quick")])
        quiet(self, plan_card(home))


if __name__ == "__main__":
    unittest.main()
