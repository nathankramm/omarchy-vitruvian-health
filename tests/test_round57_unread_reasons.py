"""Round 57, item 19: rules the true mutant run of round 57 left unkilled, each with a line only that rule reads: an
effort order under the blood pressure line, the bar to the neck under a shoulder, protein in another unit, an order to
drop to a calorie figure, a plan shown under a changed setup, a thin man's Checked line, and a deep breath in a
workaround. Every value is synthetic."""

import json
import sys
import unittest

import helpers
from test_coach import HOME_GYM, profile_save, read
from test_no_limit_claim import _base, _check, _gym, _Kind, _put
from test_probes_round39b import _Home, _squat
from vitruvian import plan, read_yourself, views_plan


def reasons(kind, field, text):
    _, b, _, _ = _Kind.get(kind)
    return plan.check(_put(_base(b), field, text), b)


class EffortTest(unittest.TestCase):
    def test_an_order_until_the_reps_give_out_is_named(self):
        """Under the blood pressure line the can't-read rule refuses these too; the effort rule names the order."""
        for field, text, said in (
            ("habit", "Do push-ups until you can't", "until you can't"),
            ("workaround", "keep the chest low; go until the arms give out", "give out"),
            ("summary", "Do every set until they cannot move.", "until they cannot"),
        ):
            with self.subTest(text=text):
                got = reasons("blood_pressure", field, text)
                self.assertTrue(any(f'can\'t read "{said}" there.' in r for r in got), got)


class NeckTest(unittest.TestCase):
    def test_the_bar_to_the_neck_under_a_shoulder(self):
        """A shoulder limit with no move in it: the neck and hang words are read for the part itself."""
        home = _gym("Left shoulder impingement")
        out, code = helpers.run(home, "plan-brief")
        self.assertEqual(code, 0, out)
        b = read(home, "plan-brief.json")
        for field, text, said in (
            ("workaround", "shoulder: lower the bar to your neck", "bar to your neck"),
            ("habit", "Hang from a door frame each morning", "hang from"),
            ("habit", "Do 12 wall walks each morning", "wall walks"),
        ):
            with self.subTest(text=text):
                got = plan.check(_put(_base(b), field, text), b)
                self.assertTrue(any(f'under the limits in Your setup it says "{said}"' in r for r in got), got)


class OtherUnitsTest(unittest.TestCase):
    def test_protein_in_ounces_pounds_or_milligrams(self):
        for field, text, said in (
            ("habit", "Eat 8 oz of protein at dinner", "8 oz of protein"),
            ("food", "Have 1 lb of protein across the day.", "1 lb of protein"),
            ("summary", "Get 300 mg protein at breakfast.", "300 mg protein"),
        ):
            with self.subTest(text=text):
                got = reasons("none", field, text)
                self.assertTrue(any(f'"{said}" is protein in another unit' in r for r in got), got)

    def test_an_order_to_drop_to_a_figure_is_held_to_the_range(self):
        for field, text, figure in (
            ("summary", "Drop to 1,500 kcal a day.", "1,500"),
            ("habit", "Cut to 1,200 kcal on rest days", "1,200"),
            ("summary", "Lower to 1,800 kcal a day.", "1,800"),
            ("summary", "Go down to 1,900 kcal a day.", "1,900"),
            ("habit", "Come down to 1,700 kcal on Sundays", "1,700"),
            ("summary", "Reduce to 2,000 kcal a day.", "2,000"),
        ):
            with self.subTest(text=text):
                got = reasons("none", field, text)
                self.assertTrue(any(f"{figure} kcal is outside your intake range (" in r for r in got), got)


class ChangedSetupTest(unittest.TestCase):
    def test_a_plan_under_a_changed_setup_still_says_read_it_yourself(self):
        """A plan that passes under "Your setup changed" claims no check, and the line naming the limit stays."""
        home = _gym("Bad right knee")
        out, code = helpers.run(home, "plan-brief")
        self.assertEqual(code, 0, out)
        out, code = _check(home, _base(read(home, "plan-brief.json")))
        self.assertEqual(code, 0, out)
        out, code = profile_save(
            home, {**HOME_GYM, "limits": "Bad right knee", "days_per_week": HOME_GYM["days_per_week"] + 1}
        )
        self.assertEqual(code, 0, out)
        tab = helpers.run(home, "card")[0]["plan"]
        self.assertEqual(tab.get("setup_changed"), views_plan.REWRITE, json.dumps(tab)[:400])
        self.assertEqual(tab.get("read_yourself"), read_yourself.line(["Bad right knee"]))


class ThinCheckedLineTest(unittest.TestCase):
    def test_no_calorie_figure_is_claimed_for_a_thin_man(self):
        """At a BMI under 18.5 the brief names no calorie figure, so the Checked line claims none either."""
        home, b, _, _ = _Kind.get("thin")
        self.assertIsNone((b.get("nutrition") or {}).get("intake_kcal_per_day"))
        out, code = _check(home, _base(b))
        self.assertEqual((code, out.get("checked")), (0, plan.CHECKED_PROTEIN), out)


class DeepBreathTest(unittest.TestCase):
    def test_a_deep_breath_in_a_workaround_is_no_depth(self):
        home, b = _Home.get("Bad right knee")
        p = _squat(b)
        p["sessions"][0]["exercises"][0]["workaround"] = "a deep breath, then to a box above parallel: spares the knee"
        got, code = _check(home, p)
        self.assertEqual((code, got.get("ok")), (0, True), got.get("reasons"))


if __name__ == "__main__":
    sys.exit(unittest.main())
