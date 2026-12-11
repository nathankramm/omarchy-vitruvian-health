"""What the Plan tab says about Your setup and the numbers under a plan (U3, U5)."""

import json
import os
import unittest

import helpers
from scenarios import d
from test_coach import HOME_GYM, check, coach_home, profile_save, read, run_coach, text_of, valid_plan
from vitruvian import profile, views_plan
from vitruvian.views_plan import CHANGED_FAILING


def saved_home(**over):
    home = coach_home()
    out, code = profile_save(home, {**HOME_GYM, **over})
    assert code == 0, out
    return home


def setup_of(home):
    card, _ = helpers.run(home, "card")
    return card["plan"]["setup"]


class LimitsReadTest(unittest.TestCase):
    """U3: the line under the box says what the check holds a plan to."""

    def test_it_names_the_parts_it_read(self):
        got = setup_of(saved_home(limits="Left shoulder and right knee"))["limits_read"]
        self.assertEqual(got, "Limits read: left shoulder, right knee")

    def test_it_names_a_move_it_read(self):
        got = setup_of(saved_home(limits="No jumping"))["limits_read"]
        self.assertEqual(got, "Limits read: jumping")

    def test_it_says_when_it_read_nothing(self):
        setup = setup_of(saved_home(limits="Tired after long shifts"))
        # what it doesn't check is its own line, in the attention color (round 28, review #5)
        self.assertEqual(setup["limits_read"], "")
        self.assertEqual(setup["limits_unread"], "Vitruvian can't read: Tired after long shifts.")

    def test_a_cut_phrase_ends_on_its_ellipsis_alone(self):
        """Round 64's shots: a phrase cut to its first words ended "a little…." on the Plan tab."""
        for limits, start in (
            ("Tired after long shifts at the warehouse most days of the week", "Vitruvian can't read: Tired after"),
            ("Chest pain when I lift heavy boxes at the warehouse most days of the week", "Stops the plan: Chest pain"),
        ):
            with self.subTest(limits=limits):
                got = setup_of(saved_home(limits=limits))["limits_unread"]
                self.assertTrue(got.startswith(start), got)
                self.assertTrue(got.endswith("…") and not got.endswith("…."), got)

    def test_not_checked_ends_a_cut_phrase_on_its_ellipsis_alone(self):
        got = profile.not_checked_line(["stiff neck", "Tired after…"])
        self.assertEqual(got, f"Not checked: stiff neck, Tired after… {profile.READ_IT_YOURSELF}")

    def test_no_line_says_nothing(self):
        self.assertEqual(setup_of(saved_home(limits=""))["limits_read"], "")

    def test_no_setup_says_nothing(self):
        self.assertEqual(profile.limits_lines(None), ("", ""))


class WholeTextTest(unittest.TestCase):
    """M-23: a body part past the box's length is never lost without a word."""

    def test_a_part_at_character_210_is_read(self):
        text = "x" * 205 + ". Left knee"
        home = saved_home(limits=text)
        self.assertEqual(setup_of(home)["limits_read"], "Limits read: left knee")
        self.assertEqual(read(home, "training-profile.json")["limits"], text)

    def test_the_other_boxes_stay_cut(self):
        home = saved_home(experience={"level": "3+", "note": "y" * 250})
        self.assertEqual(len(read(home, "training-profile.json")["experience"]["note"]), profile.MAX_TEXT)

    def test_an_address_past_the_box_is_still_reported(self):
        out, code = profile_save(coach_home(), {**HOME_GYM, "limits": "x" * 205 + " 123 Main St"})
        self.assertEqual(code, 0, out)
        self.assertEqual(out["dropped"], "An address was left out of Limits.")

    def test_every_box_stops_at_the_engines_length(self):
        form = text_of("qml", "views", "SetupForm.qml")
        self.assertEqual(setup_of(saved_home())["max_text"], profile.MAX_TEXT)
        self.assertIn("root.setup.max_text", form)
        self.assertEqual(form.count("maxLength: root.textLimit"), 5)

    def test_the_line_shows_under_the_box_and_on_the_tab(self):
        self.assertIn("root.setup.limits_read", text_of("qml", "views", "SetupForm.qml"))
        self.assertIn("root.plan.setup.limits_read", text_of("qml", "views", "Plan.qml"))


def planned_home():
    home = coach_home()
    b = run_coach(home)[1]
    out, code = check(home, valid_plan(b))
    assert code == 0, out
    return home


def add(home, *entries):
    """Readings added after the plan, recorded so."""
    with open(os.path.join(home, "index.jsonl"), "a", encoding="utf-8") as f:
        for e in helpers.after_plan(home, entries):
            f.write(json.dumps(e, sort_keys=True) + "\n")


def plan_block(home, **kw):
    card, _ = helpers.run(home, "card", **kw)
    return card["plan"]


class NumbersChangedTest(unittest.TestCase):
    """U5: a height, the priority, the kidney cap or a stop under the plan says so, as a new setup does."""

    def test_a_fresh_plan_says_nothing(self):
        self.assertIsNone(plan_block(planned_home())["setup_changed"])

    def test_a_new_height_says_so(self):
        home = planned_home()
        add(home, *helpers.after_plan(home, [helpers.entry("height", 185.0, d(0), unit="cm")]))
        block = plan_block(home)
        self.assertEqual(block["setup_changed"], {"text": "Your numbers changed", "link": "Rewrite plan ›"})
        self.assertEqual(block["checked"], "")

    def test_a_new_weigh_in_alone_does_not(self):
        home = planned_home()
        add(home, helpers.entry("weight", 97.0, d(0), source="quick", unit="kg"))
        block = plan_block(home)
        self.assertIsNone(block["setup_changed"])
        self.assertNotEqual(block["checked"], "")

    def assert_refused(self, block):
        """Since round 40 (H3) a plan is held to today's brief: one that cuts under a hold, or breaks a kidney cap,
        shows nothing of itself, only the change's refusal and Rewrite plan."""
        changed = views_plan.CHANGED_FAILING[views_plan.NUMBERS["text"]]
        self.assertEqual((block["state"], block["failed"]["text"]), ("failed", changed), block.get("failed"))
        self.assertNotIn("checked", block)

    def test_a_weigh_in_under_his_ideal_weight_says_so(self):
        """Round 29: at or under his ideal weight (93.9 kg at 6'2") the priority holds the weight, a new direction."""
        home = planned_home()
        add(home, *(helpers.entry("weight", 90.0, d(n), source="quick", unit="kg") for n in range(3)))
        self.assert_refused(plan_block(home))

    def test_a_waist_at_its_ideal_says_so(self):
        """Round 28: a waist at its ideal (0.445 × 188 cm) holds the weight too, a new direction."""
        home = planned_home()
        add(home, helpers.entry("waist", 0.445 * 188, d(0), source="checkin", unit="cm"))
        self.assert_refused(plan_block(home))

    def test_a_new_day_alone_does_not(self):
        self.assertIsNone(plan_block(planned_home(), today="2026-11-02")["setup_changed"])

    def test_a_kidney_cap_says_so(self):
        home = planned_home()
        e = helpers.entry("egfr", 50, d(0), "document", unit="mL/min/1.73m2")
        add(home, e)
        self.assert_refused(plan_block(home))

    def test_a_changed_setup_wins_the_line(self):
        home = planned_home()
        out, code = profile_save(home, {**HOME_GYM, "days_per_week": 2})
        self.assertEqual(code, 0, out)
        add(home, *helpers.after_plan(home, [helpers.entry("height", 185.0, d(0), unit="cm")]))
        # the new height's ideals no longer trace the plan's numbers, which the record of its own day gave it: it still
        # shows, under the setup's line, claiming nothing (round 40, H3; round 38's M4 hid it)
        block = plan_block(home)
        self.assertEqual((block["state"], block["setup_changed"], block["checked"]), ("active", views_plan.REWRITE, ""))
        # a kidney cap after it is a rule it breaks: it shows nothing of itself, under the setup's line
        add(home, *helpers.after_plan(home, [helpers.entry("egfr", 50, d(0), "document", unit="mL/min/1.73m2")]))
        block = plan_block(home)
        self.assertEqual((block["state"], block["failed"]["text"]), ("failed", CHANGED_FAILING["Your setup changed"]))

    def test_a_plan_with_no_fingerprint_says_so(self):
        """A plan from before U5 is an older format, which says it can't be read; a file of today's format with its
        fingerprint taken out earned the Checked line under a later kidney cap (round 40, H3), so it says the numbers
        changed."""
        home = planned_home()
        folder = os.path.join(home, "plans")
        name = os.listdir(folder)[0]
        old = read(home, os.path.join("plans", name))
        del old["index_id"]
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            json.dump(old, f)
        self.assertEqual(plan_block(home)["setup_changed"], views_plan.NUMBERS)

    def test_the_fingerprint_is_never_the_brief_id(self):
        home = planned_home()
        accepted = read(home, os.path.join("plans", os.listdir(os.path.join(home, "plans"))[0]))
        self.assertNotEqual(accepted["index_id"], accepted["brief_id"])
        self.assertEqual(len(accepted["index_id"]), 64)


if __name__ == "__main__":
    unittest.main()
