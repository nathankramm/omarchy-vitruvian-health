"""The Plan tab's one layout (D352; the owner, 2026-11-17: "workouts in column 1 and all others in column 2 always
unless not in full screen"). Plans of 1 to 7 days, with today's text and about twice it, at 760, 1100, 1280 and 1920 px
and 80%, 100% and 150%, each in the real window offscreen (tools/plan_layouts.py): every day in the first column in
order; Progression, Habits, Food and Summary in the reading column beside them, level with DAY 1 and held in
view as the window scrolls to the middle and the end; one column, the days and then the rest, exactly where the widest
row as painted can't keep its line beside the gutter and 50 characters; Focus a line of the setup, and a rule across the
plan under it; the layout rules; no binding loop, and the UI thread never held past 50 ms while the window scrolls by
the wheel and is dragged through the width where the columns change (round 34b)."""

import os
import sys
import tempfile
import unittest

from test_layout import PLAN_RULES, RULES
from test_seamless import HAS_SHELL, NEEDS, sample

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import plan_layouts  # noqa: E402

SECTIONS = ("Progression", "Habits", "Food", "Summary")


def ints(m, key):
    return [int(x) for x in m.get(key, "").split(",") if x != ""]


def num(m, key):
    return float(m.get(key, "nan"))


def two(m):
    return m.get("two") == "true"


@unittest.skipUnless(HAS_SHELL, NEEDS)
class MatrixTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        cls.results = plan_layouts.matrix(sample(), root, jobs=4)

    def test_every_case_was_measured(self):
        self.assertEqual(len(self.results), 7 * 2 * 4 * 3)
        for case, m in self.results:
            plan = case[0]
            with self.subTest(case=case):
                self.assertEqual(m["returncode"], 0)
                self.assertIn(m.get("two"), ("true", "false"))
                self.assertEqual(int(m.get("days", "-1")), plan[0])

    def test_no_binding_loop_in_any_case(self):
        # round 34b: a measure that fed the layout chosen from it froze the owner's shell
        for case, m in self.results:
            with self.subTest(case=case):
                self.assertEqual(m["loops"], [])

    def test_the_layout_rules_hold(self):
        for case, m in self.results:
            with self.subTest(case=case):
                got = {r: int(m.get(f"layout_plan_{r}", "-1")) for r in RULES + PLAN_RULES if r != "heading"}
                found = [i for i in m["issues"] if " heading: " not in i]
                self.assertEqual({k: v for k, v in got.items() if v}, {}, found[:6])

    def test_two_columns_exactly_where_the_widest_row_keeps_its_line_beside_50_characters(self):
        """The threshold is the rows' own width at the zoom, as painted: never a number guessed for the window."""
        for case, m in self.results:
            with self.subTest(case=case):
                if m.get("layout_plan_form") == "oneline":
                    self.assertAlmostEqual(num(m, "rows_need"), num(m, "painted_rows"), delta=1.0)
                else:
                    # stacked: no row fits its line in the one column either
                    self.assertGreater(num(m, "rows_need"), min(num(m, "plan_width"), 1000 * case[3] / 100))
                room = num(m, "plan_width") - num(m, "gutter") - num(m, "side_least")
                self.assertEqual(two(m), room >= num(m, "rows_need"))

    def test_beside_the_reading_column_every_row_keeps_its_line(self):
        for case, m in self.results:
            with self.subTest(case=case):
                if two(m):
                    self.assertEqual(m.get("layout_plan_form"), "oneline")
                    self.assertGreaterEqual(num(m, "left_width"), num(m, "painted_rows") - 0.5)
                    self.assertGreaterEqual(num(m, "side_width"), num(m, "side_least") - 0.5)
                    self.assertLessEqual(num(m, "side_width"), num(m, "side_most") + 0.5)

    def test_every_day_in_the_first_column_in_order(self):
        for case, m in self.results:
            with self.subTest(case=case):
                xs, ys = ints(m, "days_x"), ints(m, "days_y")
                self.assertEqual(len(set(xs)), 1)
                self.assertEqual(ys, sorted(ys))
                self.assertEqual(len(set(ys)), len(ys))

    def test_the_rest_in_the_reading_column_in_order(self):
        for case, m in self.results:
            with self.subTest(case=case):
                said = [s.rsplit("@", 1) for s in m.get("sections", "").split(",") if s]
                names = [n.title() for n, _ in said]
                self.assertEqual(names, [s for s in SECTIONS if s in names])
                self.assertIn("Summary", names)
                tops = [int(y) for _, y in said]
                self.assertEqual(tops, sorted(tops))
                days_x, days_y = ints(m, "days_x"), ints(m, "days_y")
                if two(m):
                    # level with DAY 1, past the days' column and the gutter
                    self.assertAlmostEqual(int(m["right_y"]), days_y[0], delta=1)
                    self.assertAlmostEqual(
                        int(m["right_x"]), days_x[0] + num(m, "left_width") + num(m, "gutter"), delta=1
                    )
                else:
                    self.assertGreater(int(m["right_y"]), days_y[-1])
                    self.assertEqual(int(m["right_x"]), days_x[0])

    def test_the_reading_column_stays_in_view_while_the_days_scroll(self):
        held = 0
        for case, m in self.results:
            with self.subTest(case=case):
                if not two(m) or int(m["end_max"]) <= 0:
                    continue
                gap = num(m, "pin_gap")
                opened = int(m["right_y"]) - int(m["view_y"])
                for at in ("mid", "end"):
                    # at its own place until the days pass under the window's top, then a fade's height under it, never
                    # scrolled away with the days
                    natural = opened - int(m[f"{at}_scrolled"])
                    self.assertGreaterEqual(int(m[f"{at}_right_y"]), 0)
                    self.assertLessEqual(int(m[f"{at}_right_y"]), max(gap, natural) + 1)
                # it ends with the days or inside the window, never past its foot
                self.assertLessEqual(int(m["end_right_bottom"]), int(m["view_h"]) + 1)
                if int(m["mid_right_tall"]) > int(m["mid_right_h"]) + 1:
                    # taller than the window: it scrolls on its own, from its top to the window's foot
                    self.assertAlmostEqual(int(m["mid_right_y"]) + int(m["mid_right_h"]), int(m["view_h"]), delta=1)
                held += 1
        # the matrix scrolls in two columns often: the long weeks at every width that holds them
        self.assertGreater(held, 20)

    def test_focus_is_a_line_of_the_setup_and_a_rule_parts_the_setup_from_the_plan(self):
        for case, m in self.results:
            with self.subTest(case=case):
                days_y = ints(m, "days_y")
                self.assertEqual(m.get("focus_in_header"), "true")
                self.assertGreater(int(m["focus_y"]), 0)
                self.assertLess(int(m["focus_y"]), int(m["rule_y"]))
                self.assertLess(int(m["rule_y"]), days_y[0])
                # one rule length per container: the setup's rule spans the plan's whole width in either layout,
                # never the columns' content (the owner, 2026-11-19 07:42; tests/test_plan_rules.py)
                self.assertAlmostEqual(int(m["rule_w"]), int(m["body_w"]), delta=1)

    def test_dragging_through_the_columns_never_loops(self):
        for case, m in self.results:
            with self.subTest(case=case):
                # from the window's own width to 700 px, then back a step at a time: one change each way at most
                self.assertLessEqual(int(m.get("drag_flips", "99")), 2)
                self.assertEqual(m.get("two_after"), m.get("two"))

    def test_the_ui_thread_never_holds_itself_past_50_ms(self):
        """Its own time, never the time it waited for a CPU, and longer as this machine runs slower now (D460)."""
        for case, m in self.results:
            with self.subTest(case=case):
                self.assertIn("work_ms", m)
                self.assertLessEqual(float(m.get("held_ms", "9999")), plan_layouts.limit(m), m.get("held_ms"))

    def test_the_owners_shape_reads_beside_the_reading_column(self):
        (days, exercises), window, zoom = plan_layouts.OWNERS
        for case, m in self.results:
            if case == ((days, exercises), "short", window, zoom):
                self.assertTrue(two(m))
                self.assertEqual(m.get("layout_plan_form"), "oneline")
                return
        self.fail("the owner's case was not measured")


if __name__ == "__main__":
    unittest.main()
