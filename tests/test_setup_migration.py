"""D181: a top weight saved before "Weights you have" becomes a one-item list, so no lighter weight is
ever assumed, and the migration alone is no change to Your setup. `tests/fixtures/eras` holds what the
engines at 93e33b7, 671a8fa and bbd511a wrote themselves, on the synthetic sample: dumbbells to 50 lb
(23 kg in the metric folder) and kettlebells to 75 lb, a plan accepted on that setup."""

import json
import os
import shutil
import tempfile
import unittest

import helpers
from test_coach import HOME_GYM, exercise, one_day, read, valid_plan
from vitruvian import plan_recheck, profile

ERAS = ("93e33b7", "671a8fa", "bbd511a", "bbd511a-metric")
PLAN = "plans/2026-10-30.json"


def units(era):
    return "metric" if era.endswith("metric") else "us"


def record(era):
    home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), era)
    shutil.copytree(os.path.join(helpers.FIXTURES, "sample"), home)
    shutil.copytree(os.path.join(helpers.FIXTURES, "eras", era), home, dirs_exist_ok=True)
    return home


def run(home, era, *args):
    return helpers.run(home, "--units", units(era), *args)


def plan_card(home, era):
    """The plan as the tab shows it, an era's plan in its older format shown as saved: the window shows nothing of one
    (round 38, M4), and these tests ask only what the fingerprint says (VITRUVIAN_PLANS_AS_SAVED)."""
    return helpers.run(home, "--units", units(era), "card", env={plan_recheck.AS_SAVED: "1"})[0]["plan"]


def in_each_era(test):
    def each(self):
        for era in ERAS:
            with self.subTest(era=era):
                test(self, era, record(era))

    return each


class ReadsAsOneItemTest(unittest.TestCase):
    @in_each_era
    def test_the_top_weight_is_the_one_weight(self, era, home):
        run(home, era, "plan-brief")
        gear = read(home, "plan-brief.json")["training_profile"]["equipment"]
        self.assertEqual(list(gear["kettlebells"]), ["weights_lb"])
        self.assertEqual(len(gear["kettlebells"]["weights_lb"]), 1)
        self.assertEqual(gear["dumbbells"], {"weights_lb": [50.706 if units(era) == "metric" else 50]})

    @in_each_era
    def test_the_line_says_one_weight(self, era, home):
        line = plan_card(home, era)["profile_line"]
        self.assertIn("dumbbell 23 kg" if units(era) == "metric" else "dumbbell 50 lb", line)
        self.assertIn("kettlebell 34 kg" if units(era) == "metric" else "kettlebell 75 lb", line)

    @in_each_era
    def test_the_box_shows_it(self, era, home):
        boxes = plan_card(home, era)["setup"]["values"]["equipment"]
        self.assertEqual(boxes["dumbbells"], "23" if units(era) == "metric" else "50")

    @in_each_era
    def test_a_read_leaves_the_file_as_it_is(self, era, home):
        path = os.path.join(home, profile.FILE)
        with open(path, "rb") as f:
            before = f.read()
        run(home, era, "card")
        with open(path, "rb") as f:
            self.assertEqual(f.read(), before)


# their plan's loads are in pounds while the window is metric: "Your units changed", never "Your setup changed". (Their
# sample is under his ideal weight, which round 29's rule reads as no cut; today's rules read the record of the plan's
# own day the same way, so nothing moved since it, round 65.)
UNITS_NOW = ("bbd511a-metric",)
UNITS_CHANGED = {"text": "Your units changed", "link": "Rewrite plan ›"}


def no_setup_change(test, era, card):
    if era in UNITS_NOW:
        test.assertEqual(card["setup_changed"], UNITS_CHANGED)
    else:
        test.assertIsNone(card["setup_changed"])


class PlanStaysTest(unittest.TestCase):
    @in_each_era
    def test_no_false_your_setup_changed(self, era, home):
        card = plan_card(home, era)
        self.assertEqual(card["state"], "active")
        no_setup_change(self, era, card)
        # a plan in an older format, shown as saved, claims nothing: today's check can't hold it (round 37)
        self.assertEqual(card["checked"], "")

    @in_each_era
    def test_the_fingerprint_is_the_plans_own(self, era, home):
        part = profile.setup_part(profile.migrate(read(home, profile.FILE)))
        self.assertEqual(profile.setup_id(part), read(home, PLAN)["setup_id"])

    @in_each_era
    def test_saving_the_same_boxes_is_no_change(self, era, home):
        """The file takes the new form on the first Save, and the plan still stands."""
        boxes = plan_card(home, era)["setup"]["values"]["equipment"]
        setup = {
            **HOME_GYM,
            "where": {"kind": "home", "place": "Austin, TX"},
            "equipment": {k: {"weights": boxes[k]} if k in ("dumbbells", "kettlebells") else True for k in boxes},
            "days_per_week": 4,
            "minutes_per_session": 60,
            "limits": "Left shoulder hurts pressing overhead.",
            "experience": {"level": "3+", "note": "Enjoys rowing; avoids running."},
        }
        out, code = run(home, era, "profile-save", json.dumps(setup))
        self.assertEqual(code, 0, out)
        self.assertNotIn("max_lb", json.dumps(read(home, profile.FILE)))
        no_setup_change(self, era, plan_card(home, era))

    @in_each_era
    def test_a_real_edit_still_says_so(self, era, home):
        raw = read(home, profile.FILE)
        raw["equipment"]["kettlebells"] = {"weights_lb": [35, 75]}
        with open(os.path.join(home, profile.FILE), "w", encoding="utf-8") as f:
            json.dump(raw, f)
        self.assertEqual(plan_card(home, era)["setup_changed"]["text"], "Your setup changed")

    def test_a_list_of_two_never_hashes_as_a_top_weight(self):
        part = {"equipment": {"kettlebells": {"weights_lb": [35, 75]}}}
        self.assertNotEqual(profile.setup_id(part), profile.setup_id({"equipment": {"kettlebells": {"max_lb": 75}}}))
        self.assertNotEqual(profile.setup_id(part), profile.setup_id({"equipment": {"kettlebells": {"max_lb": 35}}}))


class OldBriefTest(unittest.TestCase):
    @in_each_era
    def test_a_brief_from_before_is_written_again_once(self, era, home):
        """plan-check compares the brief with the record: the old shape reads as a move, and the agent
        reads the new brief, never a top weight."""
        with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
            json.dump({"format": 7}, f)
        out, code = run(home, era, "plan-check")
        self.assertEqual(code, 1, out)
        self.assertIn("Your setup", out["reasons"][0])
        self.assertNotIn("max_lb", json.dumps(read(home, "plan-brief.json")))


class OddFileTest(unittest.TestCase):
    def line_of(self, value):
        p = {
            "format": profile.FORMAT,
            "where": {"kind": "home", "place": ""},
            "equipment": {"kettlebells": {"max_lb": value}},
            "days_per_week": 3,
            "minutes_per_session": 45,
        }
        return profile.line(profile.migrate(p), "us")

    def test_a_weight_that_is_no_weight_reads_as_none(self):
        for value in ("heavy", 0, -5, None, True, [75]):
            self.assertIn("Home: kettlebells ·", self.line_of(value), value)

    def test_a_weight_that_is_no_weight_leaves_no_list(self):
        for value in ("heavy", 0, -5, None, True, [75]):
            got = profile.migrate({"equipment": {"kettlebells": {"max_lb": value}}})
            self.assertEqual(got["equipment"]["kettlebells"], {}, value)

    def test_a_number_saved_as_text_never_crashes(self):
        self.assertIn("Home: kettlebell 75 lb ·", self.line_of(75))

    def test_a_top_weight_on_an_item_with_no_box_still_reads(self):
        p = {
            "where": {"kind": "home", "place": ""},
            "equipment": {"sled": {"max_lb": 90}},
            "days_per_week": 3,
            "minutes_per_session": 45,
        }
        self.assertIn("Home: sled 90 lb ·", profile.line(profile.migrate(p), "us"))

    def test_a_setup_with_nothing_to_migrate_is_the_same(self):
        p = {"where": {"kind": "home"}, "equipment": {"bands": {}}}
        self.assertEqual(profile.migrate(p), p)

    def test_a_kind_from_before_d158_still_migrates(self):
        p = {"where": {"kind": "minimal"}, "equipment": {"kettlebells": {"max_lb": 75}}}
        got = profile.migrate(p)
        self.assertEqual(got["where"]["kind"], "home")
        self.assertEqual(got["equipment"]["kettlebells"], {"weights_lb": [75]})


class LoadsAfterMigrationTest(unittest.TestCase):
    """The reason for the one-item list: "kettlebells to 75 lb" never reads as a lighter bell."""

    def checked(self, load):
        home = record("bbd511a")
        run(home, "bbd511a", "plan-brief")
        b = read(home, "plan-brief.json")
        ex = exercise("kb_deadlift", "Kettlebell deadlift", load=load)
        with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
            json.dump(valid_plan(b, sessions=one_day(ex)), f)
        return run(home, "bbd511a", "plan-check")

    def test_the_one_weight_passes(self):
        out, code = self.checked("the 75 lb kettlebell")
        self.assertEqual([r for r in out.get("reasons", []) if "75 lb" in r], [])

    def test_a_lighter_weight_is_refused(self):
        out, code = self.checked("the 35 lb kettlebell")
        self.assertEqual(code, 1, out)
        self.assertTrue(any("35 lb" in r and "Your setup" in r for r in out["reasons"]), out)


if __name__ == "__main__":
    unittest.main()
