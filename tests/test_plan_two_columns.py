"""The Plan tab keeps two columns for longer rows (round 31, the owner's real use): at full screen on his laptop (1920 ×
1200 at 150%, a 1280 × 774 window) his rows ("the 65 lb kettlebell · rest 60 s · 2 reps in reserve") are wider than the
sample's, and two columns needed the right one at its full 75 characters, so the tab fell back to one. The right column
now flexes from 75 characters down to 50, both reading widths: two columns whenever the days keep every row on one line
beside at least 50 characters."""

import contextlib
import glob
import json
import os
import unittest

from test_layout import PLAN_RULES, RULES, SIZES, full_screen, measured
from test_seamless import HAS_SHELL, NEEDS, sample

LOAD = "the 65 lb kettlebell"
SIDE = """
        function () {
            var r = rig.byName("plan-right"), p = rig.view();
            rig.say("plan_left", p ? p.leftWidth : -1);
            rig.say("plan_side", r ? r.width : -1);
            rig.say("plan_side_least", p ? p.sideLeast : -1);
            rig.say("plan_side_most", p ? p.sideMost : -1);
        },
"""


@contextlib.contextmanager
def as_saved():
    """The owner's rows are a hand-made plan: read as saved, never held to plan-check again (D371), here only."""
    os.environ["VITRUVIAN_PLANS_AS_SAVED"] = "1"
    try:
        yield
    finally:
        del os.environ["VITRUVIAN_PLANS_AS_SAVED"]


def owners_rows(load=LOAD):
    """The sample with every lift and hold carrying a load as long as the owner's."""
    home = sample()
    for path in glob.glob(os.path.join(home, "plans", "*.json")):
        with open(path, encoding="utf-8") as f:
            p = json.load(f)
        for s in p.get("sessions") or []:
            for ex in s.get("exercises") or []:
                if "sets" in ex and not ex.get("load"):
                    ex["load"] = load
        with open(path, "w", encoding="utf-8") as f:
            json.dump(p, f, ensure_ascii=False)
    return home


# rows a little longer than the owner's: on one line they fit beside the right column, and with "Don't have this" in
# a column past them they wouldn't (round 32, the owner's Plan tab at 16:30)
LONGER = "the 65 lb kettlebell, both hands"
LINK = """
        function () {
            var p = rig.view(), shown = 0;
            rig.allNamed("gear-link").forEach(function (l) { if (l.visible && l.opacity > 0) shown += 1; });
            rig.say("link_width", p ? p.widestLink : -1);
            rig.say("links_shown", shown);
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class OwnersRowsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sizes = {name: (w, h, scale) for name, w, h, scale in SIZES}
        data = owners_rows()
        cls.m = {}
        for name in ("1920x1200 at 150%", "1280x800"):
            w, h, scale = sizes[name]
            with as_saved():
                cls.m[name] = measured(data, full_screen(("plan",)) + SIDE, w, h, scale)

    def test_two_columns_every_row_on_one_line(self):
        for size, m in self.m.items():
            with self.subTest(size=size):
                self.assertEqual(m.get("plan_two"), "true")
                self.assertEqual(m.get("layout_plan_form"), "oneline")
                got = {rule: int(m.get(f"layout_plan_{rule}", "-1")) for rule in RULES + PLAN_RULES}
                self.assertEqual({k: v for k, v in got.items() if v}, {})

    def test_the_right_column_keeps_50_characters(self):
        for size, m in self.m.items():
            with self.subTest(size=size):
                side, least, most = (float(m[k]) for k in ("plan_side", "plan_side_least", "plan_side_most"))
                self.assertGreater(least, 0)
                self.assertLess(least, most)
                self.assertGreaterEqual(side, least - 0.5)
                self.assertLessEqual(side, most + 0.5)


# round 37: one layout, the days beside the reading column wherever the rows keep their line (D352)
FULL = full_screen(("plan",))


@unittest.skipUnless(HAS_SHELL, NEEDS)
class OwnersRowsWithTheLinkTest(unittest.TestCase):
    """Round 32: at 1280 × 774 the owner's rows with "Don't have this" on a row keep two columns. Round 36: the link
    takes no room and shows only over its row or with the keyboard on it, never under every row (the owner, 2026-11-16:
    "and all say don't have this rather only coming up when hovering")."""

    @classmethod
    def setUpClass(cls):
        w, h, scale = {name: (w, h, scale) for name, w, h, scale in SIZES}["1920x1200 at 150%"]
        with as_saved():
            cls.m = {load: measured(owners_rows(load), FULL + LINK, w, h, scale) for load in (LOAD, LONGER)}

    def test_his_rows_and_the_link_keep_two_columns(self):
        for load, m in self.m.items():
            with self.subTest(load=load):
                self.assertGreater(float(m["link_width"]), 0)
                self.assertEqual(m.get("plan_two"), "true")
                self.assertEqual(m.get("layout_plan_form"), "oneline")
                got = {rule: int(m.get(f"layout_plan_{rule}", "-1")) for rule in RULES + PLAN_RULES}
                self.assertEqual({k: v for k, v in got.items() if v}, {})

    def test_no_link_shows_with_nothing_over_its_row(self):
        for load, m in self.m.items():
            with self.subTest(load=load):
                self.assertEqual(m["links_shown"], "0")


if __name__ == "__main__":
    unittest.main()
