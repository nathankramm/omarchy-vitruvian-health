"""D181: "Weights you have". A comma list is exactly those weights, a range an adjustable item, in
the user's units or the unit typed; the Your setup line stays short."""

import json
import unittest

import helpers
import scenarios
from test_coach import HOME_GYM, coach_home, exercise, home_with_setup, one_day, read, text_of, valid_plan
from vitruvian import plan_gear, profile


def saved(box, sysname="us", key="kettlebells"):
    home = coach_home()
    setup = {**HOME_GYM, "equipment": {key: {"weights": box}}}
    out, code = helpers.run(home, "--units", sysname, "profile-save", json.dumps(setup))
    return home, out, code


def stored(box, sysname="us", key="kettlebells"):
    home, out, code = saved(box, sysname, key)
    assert code == 0, out
    return read(home, "training-profile.json")["equipment"][key]


def form_of(home, sysname="us"):
    return helpers.run(home, "--units", sysname, "card")[0]["plan"]["setup"]


class ListTest(unittest.TestCase):
    def test_a_comma_list_is_exactly_those_weights(self):
        self.assertEqual(stored("35, 53, 75"), {"weights_lb": [35, 53, 75]})

    def test_one_weight_is_a_list_of_one(self):
        self.assertEqual(stored("75"), {"weights_lb": [75]})

    def test_the_list_reads_lightest_first_with_no_repeat(self):
        self.assertEqual(stored("75,35, 53,35"), {"weights_lb": [35, 53, 75]})

    def test_a_trailing_comma_is_no_weight(self):
        self.assertEqual(stored("35, 53,"), {"weights_lb": [35, 53]})

    def test_a_number_saves_as_a_list_of_one(self):
        self.assertEqual(stored(75), {"weights_lb": [75]})

    def test_blank_keeps_the_item_with_no_weights(self):
        self.assertEqual(stored(""), {})
        self.assertEqual(stored("   "), {})


class RangeTest(unittest.TestCase):
    def test_a_hyphen_or_an_en_dash_means_adjustable(self):
        for box in ("5-50", "5–50", "5 - 50", "5 – 50", "5–50 lb", "5 lb – 50 lb"):
            self.assertEqual(stored(box, key="dumbbells"), {"range_lb": [5, 50]}, box)

    def test_half_weights(self):
        self.assertEqual(stored("2.5-52.5", key="dumbbells"), {"range_lb": [2.5, 52.5]})


class UnitTest(unittest.TestCase):
    def test_the_users_units_read_the_box(self):
        self.assertEqual(stored("16, 24", "metric"), {"weights_lb": [35.274, 52.911]})
        self.assertEqual(stored("2-24", "metric", "dumbbells"), {"range_lb": [4.409, 52.911]})

    def test_a_typed_unit_wins(self):
        self.assertEqual(stored("35, 53 lb", "metric"), {"weights_lb": [35, 53]})
        self.assertEqual(stored("16, 24 kg", "us"), {"weights_lb": [35.274, 52.911]})
        self.assertEqual(stored("16 kg, 24 kg", "us"), {"weights_lb": [35.274, 52.911]})

    def test_each_number_may_say_its_own(self):
        self.assertEqual(stored("35 lb, 24 kg", "us"), {"weights_lb": [35, 52.911]})


class RefusalTest(unittest.TestCase):
    def refused(self, box, sysname="us"):
        _, out, code = saved(box, sysname)
        self.assertEqual(code, 1, (box, out))
        return out

    def test_what_is_neither_a_list_nor_a_range(self):
        for box in ("heavy", "to 50", "5-50, 60", "35; 53", "35 53", ",", "1-2-3", "-5"):
            self.refused(box)

    def test_a_range_runs_low_to_high(self):
        self.refused("50-5")
        self.refused("5-5")

    def test_a_weight_is_above_nothing_and_at_most_1000_lb(self):
        for box in ("0", "35, 0", "1001", "5-2000"):
            self.refused(box)

    def test_a_number_too_long_to_be_a_weight(self):
        self.refused("9" * 199)
        self.refused("9" * 400)

    def test_the_limit_reads_after_the_conversion(self):
        self.refused("500", "metric")
        self.assertEqual(stored("450", "metric"), {"weights_lb": [992.08]})

    def test_a_type_that_is_no_box(self):
        for box in (True, ["35"], {"a": 1}):
            self.refused(box)

    def test_a_box_past_the_setups_length(self):
        self.refused(", ".join(["35"] * 60))

    def test_the_form_says_which_box_in_the_users_units(self):
        self.assertEqual(
            self.refused("heavy")["shown"],
            ["Kettlebell weights must be a list like 35, 53, 75 or a range like 5–50, in pounds."],
        )
        self.assertEqual(
            self.refused("heavy", "metric")["shown"],
            ["Kettlebell weights must be a list like 16, 24, 32 or a range like 2–24, in kilograms."],
        )

    def test_a_top_weight_is_no_longer_a_setup_key(self):
        """Dropped quietly it would read as no weights at all, and a stale caller would never know."""
        setup = {**HOME_GYM, "equipment": {"dumbbells": {"max_lb": "50"}}}
        out, code = helpers.run(coach_home(), "profile-save", json.dumps(setup))
        self.assertEqual(code, 1, out)
        self.assertEqual(out["reasons"], ["equipment.dumbbells.max_lb is not a setup key"])


class BoxTest(unittest.TestCase):
    def box(self, typed, sysname="us", key="kettlebells"):
        home, out, code = saved(typed, sysname, key)
        self.assertEqual(code, 0, out)
        return form_of(home, sysname)["values"]["equipment"][key]

    def test_it_reads_back_as_typed(self):
        self.assertEqual(self.box("35,53, 75"), "35, 53, 75")
        self.assertEqual(self.box("5-50", key="dumbbells"), "5–50")
        self.assertEqual(self.box("16, 24", "metric"), "16, 24")
        self.assertEqual(self.box("2.5-22.5", "metric", "dumbbells"), "2.5–22.5")

    def test_a_saved_box_saves_the_same(self):
        for typed, sysname, key in (
            ("35, 53", "us", "kettlebells"),
            ("5–50", "us", "dumbbells"),
            ("16, 24", "metric", "kettlebells"),
        ):
            home, _, _ = saved(typed, sysname, key)
            first = read(home, "training-profile.json")["equipment"]
            value = form_of(home, sysname)["values"]["equipment"][key]
            setup = {**HOME_GYM, "equipment": {key: {"weights": value}}}
            helpers.run(home, "--units", sysname, "profile-save", json.dumps(setup))
            self.assertEqual(read(home, "training-profile.json")["equipment"], first, typed)

    def test_the_form_names_the_box(self):
        form = form_of(saved("75")[0])
        rows = {e["id"]: e for e in form["equipment"] if e["weights"]}
        self.assertEqual(set(rows), {"dumbbells", "kettlebells"})
        self.assertEqual(rows["kettlebells"]["weights_label"], "Kettlebells · Weights you have")
        self.assertEqual(rows["dumbbells"]["weights_label"], "Dumbbells · Weights you have")
        self.assertEqual(form["labels"]["weights_hint"], "e.g. 35, 53, 75, or 5–50 if adjustable")
        self.assertEqual(form["labels"]["weights_unit"], "lb")

    def test_a_metric_hint_is_in_kilograms(self):
        form = form_of(saved("16", "metric")[0], "metric")
        self.assertEqual(form["labels"]["weights_hint"], "e.g. 16, 24, 32, or 2–24 if adjustable")
        self.assertEqual(form["labels"]["weights_unit"], "kg")

    def test_the_window_paints_the_engines_words_and_sends_the_box(self):
        form = text_of("qml", "views", "SetupForm.qml")
        self.assertIn("modelData.weights_label", form)
        self.assertIn("root.labels.weights_hint", form)
        self.assertIn('"weights": root.ticked[e.id]', form)
        self.assertNotIn("max_lb", form)

    def test_a_gyms_stated_weights_show_their_box(self):
        """A list binds the plan now: it never sits behind Edit gym equipment."""
        gear = {k: {} for k in profile.commercial_gym()}
        gym = {"where": {"kind": "gym", "place": ""}, "equipment": gear}
        self.assertFalse(profile.equipment_open(gym))
        gym["equipment"] = {**gear, "dumbbells": {"weights_lb": [120]}}
        self.assertTrue(profile.equipment_open(gym))


class LineTest(unittest.TestCase):
    def line(self, box, sysname="us", key="kettlebells"):
        _, out, code = saved(box, sysname, key)
        self.assertEqual(code, 0, out)
        return out["line"]

    def test_one_kettlebell(self):
        self.assertIn("Home: kettlebell 75 lb ·", self.line("75"))

    def test_a_list(self):
        self.assertIn("Home: kettlebells 35, 53, 75 lb ·", self.line("35, 53, 75"))

    def test_a_range(self):
        self.assertIn("Home: dumbbells 5–50 lb ·", self.line("5–50", key="dumbbells"))

    def test_one_dumbbell(self):
        self.assertIn("Home: dumbbell 50 lb ·", self.line("50", key="dumbbells"))

    def test_no_weights_stated(self):
        self.assertIn("Home: kettlebells ·", self.line(""))

    def test_the_users_units(self):
        self.assertIn("kettlebells 16, 24 kg ·", self.line("16, 24", "metric"))
        self.assertIn("dumbbells 2.5–22.5 kg ·", self.line("2.5-22.5", "metric", "dumbbells"))

    def test_a_gym_adds_what_it_has_past_the_standard_list(self):
        gear = {k: {} for k in profile.commercial_gym()}
        gym = {
            **HOME_GYM,
            "where": {"kind": "gym", "place": ""},
            "equipment": {**gear, "kettlebells": {"weights_lb": [75]}},
        }
        self.assertIn("plus kettlebell 75 lb", profile.line(gym, "us"))


BELL = ("kb_deadlift", "Kettlebell deadlift")
PRESS = ("db_goblet_squat", "Goblet squat")


class OwnedLoadTest(unittest.TestCase):
    """plan-check, end to end: a load the person doesn't own never reaches the tab."""

    def checked(self, box, load, gear=BELL, key="kettlebells", sysname="us"):
        setup = {**HOME_GYM, "equipment": {key: {"weights": box}}}
        home, b = home_with_setup(scenarios.mockup(), setup)
        helpers.run(home, "--units", sysname, "plan-brief")
        b = read(home, "plan-brief.json")
        ex = exercise(*gear, load=load)
        with open(f"{home}/plan.json", "w", encoding="utf-8") as f:
            json.dump(valid_plan(b, sessions=one_day(ex)), f)
        return helpers.run(home, "--units", sysname, "plan-check")

    def load_reasons(self, *args, **kw):
        out, _ = self.checked(*args, **kw)
        return [r for r in out.get("reasons", []) if "Your setup" in r or "in the brief" in r]

    def test_nathans_75_lb_bell_is_the_only_weight(self):
        self.assertEqual(self.load_reasons("75", "the 75 lb kettlebell"), [])
        self.assertEqual(
            self.load_reasons("75", "the 53 lb kettlebell"),
            [
                'exercise "Kettlebell deadlift": 53 lb is not a weight in Your setup (75 lb): '
                "state one of those, or choose a different exercise"
            ],
        )

    def test_a_list_is_exactly_those_weights(self):
        for load in ("the 35 lb kettlebell", "the 53 lb kettlebell", "the 75 lb kettlebell"):
            self.assertEqual(self.load_reasons("35, 53, 75", load), [], load)
        for load in ("the 44 lb kettlebell", "the 20 lb kettlebell", "the 80 lb kettlebell"):
            self.assertEqual(len(self.load_reasons("35, 53, 75", load)), 1, load)

    def test_a_range_is_any_weight_between_its_ends(self):
        for load in ("the 5 lb dumbbells", "the 17.5 lb dumbbells", "the 50 lb dumbbells"):
            self.assertEqual(self.load_reasons("5–50", load, PRESS, "dumbbells"), [], load)

    def test_outside_a_range(self):
        for load in ("the 3 lb dumbbells", "the 55 lb dumbbells"):
            got = self.load_reasons("5–50", load, PRESS, "dumbbells")
            self.assertEqual(len(got), 1, load)
            self.assertIn("is outside the weights in Your setup (5–50 lb)", got[0])

    def test_every_number_in_a_load_is_read(self):
        self.assertEqual(self.load_reasons("35, 53, 75", "the 35 lb kettlebell, then the 53 lb one"), [])
        self.assertEqual(len(self.load_reasons("35, 53, 75", "the 35 lb kettlebell, then the 40 lb one")), 1)
        self.assertEqual(len(self.load_reasons("5–50", "from 20 to 60 lb", PRESS, "dumbbells")), 1)

    def test_kilograms_read_in_their_own_unit(self):
        self.assertEqual(self.load_reasons("16, 24 kg", "the 16 kg kettlebell", sysname="metric"), [])
        self.assertEqual(len(self.load_reasons("16, 24 kg", "the 20 kg kettlebell", sysname="metric")), 1)
        self.assertEqual(self.load_reasons("35, 53", "the 24 kg kettlebell"), [])

    def test_the_reason_reads_in_the_loads_unit(self):
        got = self.load_reasons("16, 24 kg", "the 20 kg kettlebell", sysname="metric")
        self.assertIn("(16, 24 kg)", got[0])

    def test_no_weights_stated_traces_as_any_number(self):
        """A blank box vouches for nothing: a load still has to come from the brief."""
        self.assertEqual(
            self.load_reasons("", "the 30 lb kettlebell"), ['exercise "Kettlebell deadlift": 30 lb is not in the brief']
        )

    def test_gear_with_no_box_traces_as_any_number(self):
        got = self.load_reasons("5–50", "the 137 lb bar", ("barbell_back_squat", "Back squat"), "dumbbells")
        self.assertIn("137 lb is not in the brief", " ".join(got))

    def test_a_load_with_no_weight_passes(self):
        self.assertEqual(self.load_reasons("75", "a weight you could lift 3 more times"), [])

    def test_a_number_that_is_no_weight_still_traces(self):
        got = self.load_reasons("5–50", "20 lb for 777 kcal", PRESS, "dumbbells")
        self.assertEqual(got, ['exercise "Goblet squat": 777 kcal is not in the brief'])


class CheckLoadTest(unittest.TestCase):
    CATALOG = {"kb": {"equipment": ["kettlebells"]}, "db": {"equipment": ["dumbbells", "bench_flat"]}}

    def reasons(self, load, item, gear="kb", key="kettlebells"):
        prof = {"equipment": {key: item}}
        return plan_gear.check_load({"id": gear, "name": "x", "load": load}, prof, self.CATALOG)

    def test_room_for_rounding_either_way(self):
        self.assertEqual(self.reasons("24 kg", {"weights_lb": [53]}), [])
        self.assertEqual(self.reasons("2.3 kg", {"range_lb": [5, 50]}, "db", "dumbbells"), [])
        self.assertEqual(self.reasons("23 kg", {"range_lb": [5, 50]}, "db", "dumbbells"), [])

    def test_never_more_than_rounding(self):
        self.assertEqual(len(self.reasons("54 lb", {"weights_lb": [53]})), 1)
        self.assertEqual(len(self.reasons("24 kg", {"range_lb": [5, 50]}, "db", "dumbbells")), 1)
        self.assertEqual(len(self.reasons("1.5 kg", {"range_lb": [5, 50]}, "db", "dumbbells")), 1)

    def test_a_second_item_of_an_exercise_is_read_too(self):
        self.assertEqual(len(self.reasons("9 lb", {"weights_lb": [10]}, "db", "dumbbells")), 1)

    def test_an_exercise_outside_the_catalog_has_no_weights_to_hold_it_to(self):
        self.assertEqual(self.reasons("9 lb", {"weights_lb": [10]}, "other"), [])

    def test_a_setup_with_no_weights_holds_nothing(self):
        self.assertEqual(self.reasons("9 lb", {}), [])


if __name__ == "__main__":
    unittest.main()
