"""Round 20: one plan, one way. The card hands the Plan tab each row in the parts its PDF lays out: a day's
label and title, a dose's work and what follows it, the equipment the name doesn't already say, and
progression's kinds apart from their lines. The tab and the page read the same functions."""

import unittest

import helpers
from test_plan_pdf import card_plan, keep, sample_home
from vitruvian import plan_gear, plan_recheck, plan_rows, profile


def plain(text):
    """Without the joiners the card keeps a range and a number's unit with."""
    return text.replace("\u2060", "").replace("\u00a0", " ")


def shown(ex_id, name, item=""):
    ex = {"id": ex_id, "name": name, **({"item": item} if item else {})}
    return plan_rows.gear_shown(ex, profile.exercises(), profile.equipment_labels())


class GearShownTest(unittest.TestCase):
    """Item 3: an equipment word only when the exercise's name doesn't already say it."""

    def test_the_name_says_it(self):
        self.assertEqual(shown("db_curl", "Dumbbell curl"), "")
        self.assertEqual(shown("rower_steady", "Easy row to finish"), "")
        self.assertEqual(shown("rower_intervals", "Row intervals"), "")
        self.assertEqual(shown("kb_swing", "Kettlebell swing"), "")
        self.assertEqual(shown("cable_fly", "Cable fly, from high to low"), "")
        self.assertEqual(shown("trap_bar_deadlift", "Trap-bar deadlift from the high handles"), "")
        self.assertEqual(shown("pull_up", "Pull-ups"), "")
        self.assertEqual(shown("lat_pulldown", "Lat pulldown to the upper chest"), "")

    def test_bodyweight_is_no_equipment(self):
        self.assertEqual(shown("dead_bug", "Dead bug"), "")
        self.assertEqual(shown("plank", "Plank"), "")

    def test_what_the_name_leaves_out_stays(self):
        self.assertEqual(shown("barbell_back_squat", "Back squat"), "barbell, rack")
        self.assertEqual(shown("barbell_bench_press", "Bench press"), "barbell, rack")
        self.assertEqual(shown("barbell_box_squat", "Barbell box squat"), "flat bench")
        self.assertEqual(shown("hanging_knee_raise", "Hanging knee raise"), "pull-up bar")
        self.assertEqual(shown("leg_extension", "Leg extension"), "other machines")

    def test_every_item_the_name_leaves_out_in_its_order(self):
        self.assertEqual(shown("barbell_bench_press", "Press, paused"), "barbell, rack, flat bench")

    def test_the_users_own_item(self):
        self.assertEqual(shown("other", "Vest walk", "weighted vest"), "weighted vest")
        self.assertEqual(shown("other", "Weighted vest walk", "weighted vest"), "")

    def test_plan_check_never_reads_the_tabs_words(self):
        """ "row" says the rower only under a row on it: a cable row asks for no rower."""
        self.assertEqual(plan_gear.named_equipment("Seated cable row"), ["cable_stack"])
        self.assertEqual(plan_gear.named_equipment("Easy row"), [])


class PartsTest(unittest.TestCase):
    def test_a_dose_in_its_parts(self):
        self.assertEqual(
            plan_rows.dose_parts("4 × 6–8 reps · rest 120 s · 2 reps in reserve"),
            ("4 × 6–8 reps", ["rest 120 s", "2 reps in reserve"]),
        )
        self.assertEqual(plan_rows.dose_parts("Walk the dog"), ("Walk the dog", []))
        self.assertEqual(plan_rows.dose_parts(""), ("", []))

    def test_progressions_kinds_apart_from_their_lines(self):
        rows = plan_rows.progression_rows(["Lifts: Add 5 lb.", "Holds: Add 5 s.", "Add a rep each week."])
        self.assertEqual(
            rows,
            [
                {"kind": "Lifts", "text": "Add 5 lb."},
                {"kind": "Holds", "text": "Add 5 s."},
                {"kind": "", "text": "Add a rep each week."},
            ],
        )


class CardTest(unittest.TestCase):
    """The card carries the parts, so the QML lays out and never splits or compares."""

    @classmethod
    def setUpClass(cls):
        cls.plan = card_plan(sample_home())

    def test_each_day_its_bands_words(self):
        days = [(s["day"], s["title"]) for s in self.plan["sessions"]]
        self.assertEqual(days, [("Day 1", "Upper body"), ("Day 2", "Lower body"), ("Day 3", "Rowing")])

    def test_each_exercise_numbered_in_its_day(self):
        for session in self.plan["sessions"]:
            numbers = [ex["number"] for ex in session["exercises"]]
            self.assertEqual(numbers, [str(k) for k in range(1, len(numbers) + 1)])

    def test_each_dose_in_its_parts(self):
        for session in self.plan["sessions"]:
            for ex in session["exercises"]:
                self.assertEqual(" · ".join([ex["work"], *ex["details"]]), ex["prescription"], ex["name"])
        first = self.plan["sessions"][0]["exercises"][0]
        self.assertEqual(plain(first["work"]), "4 × 6–8 reps")
        self.assertEqual([plain(d) for d in first["details"]], ["rest 120 s", "2 reps in reserve"])

    def test_the_gray_lines_equipment(self):
        shown = {ex["name"]: ex["gear_shown"] for s in self.plan["sessions"] for ex in s["exercises"]}
        self.assertEqual(shown["Bench press"], "barbell, rack")
        self.assertEqual(shown["Back squat"], "barbell, rack")
        for name in ("Dumbbell curl", "Easy row to finish", "Easy row", "Row intervals", "Dead bug", "Plank"):
            self.assertEqual(shown[name], "", name)
        # the whole list stays for anything else that reads it
        self.assertEqual(self.plan["sessions"][0]["exercises"][0]["gear"], "barbell, rack, flat bench")

    def test_progression_by_kind(self):
        rows = self.plan["progression_rows"]
        self.assertEqual([r["kind"] for r in rows], ["Lifts", "Bodyweight", "Holds", "Cardio"])
        self.assertEqual([f"{r['kind']}: {r['text']}" for r in rows], self.plan["progression"])

    def test_a_format_7_line_has_no_kind(self):
        home = sample_home()
        keep(home, format=7, progression="Add a rep each week until the top of the range, then add 5 lb.")
        # an older format shows nothing in the window (round 38, M4); its lines are read as saved here
        rows = helpers.run(home, "card", env={plan_recheck.AS_SAVED: "1"})[0]["plan"]["progression_rows"]
        self.assertEqual(rows, [{"kind": "", "text": "Add a rep each week until the top of the range, then add 5 lb."}])


if __name__ == "__main__":
    unittest.main()
