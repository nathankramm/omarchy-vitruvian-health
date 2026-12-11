"""Ctrl + and Ctrl − (round 32): every view at 80%, 120% and 150% across D201's size matrix (100% is
test_layout.SizeMatrixTest's), the sample and the maximal audit sample, through the real window offscreen. The layout
rules hold at each zoom as they do at 100%: nothing cut at an edge, nothing overlapping, no line past its column, the
two-column switch and the one-line rows read from the zoomed sizes."""

import concurrent.futures
import json
import os
import shutil
import unittest

from test_layout import HELD, PLAN_RULES, PLAN_TAGS, RULES, SIZES, VIEWS, measured, visit
from test_seamless import HAS_SHELL, NEEDS, journey, sample

# the window zooms in steps of 10% (D297): 125% was no step, so it measured 100% (round 33, M22)
ZOOMS = (80, 120, 150)
# the views a zoom adds nothing new to are still measured: each is a journey of its own in VIEWS
RECORDS = ("sample", "audit")


def zoomed(data, percent):
    """A copy of a record with the window's zoom saved, as Ctrl + leaves it."""
    out = f"{data}-zoom{percent}"
    shutil.copytree(data, out)
    with open(os.path.join(out, "preferences.json"), "w", encoding="utf-8") as f:
        json.dump({"zoom_percent": percent}, f)
    return out


@unittest.skipUnless(HAS_SHELL, NEEDS)
class ZoomMatrixTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        made = {"sample": sample(), "audit": sample("--audit")}
        records = {(r, z): zoomed(made[r], z) for r in RECORDS for z in ZOOMS}
        runs = [(r, z, size) for r in RECORDS for z in ZOOMS for size in SIZES]

        def one(run):
            record, z, (_, width, height, scale) = run
            return run, measured(records[(record, z)], visit(VIEWS), width, height, scale)

        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            cls.m = {(r, z, size[0]): m for (r, z, size), m in pool.map(one, runs)}

    def test_the_window_is_zoomed(self):
        for (record, z, size), m in self.m.items():
            with self.subTest(record=record, zoom=z, size=size):
                self.assertNotIn("qml_error", m)

    def test_the_layout_rules_hold_at_every_zoom_and_size(self):
        for (record, z, size), m in self.m.items():
            for tag, _, _ in VIEWS:
                rules = RULES + (PLAN_RULES if tag in PLAN_TAGS else ())
                with self.subTest(record=record, zoom=z, size=size, view=tag):
                    found = [i for i in m["issues"] if i.startswith(tag + " ")]
                    got = {rule: int(m.get(f"layout_{tag}_{rule}", "-1")) for rule in rules}
                    self.assertEqual({k: v for k, v in got.items() if v}, {}, found[:6])


@unittest.skipUnless(HAS_SHELL, NEEDS)
class BesideATerminalTest(unittest.TestCase):
    """Round 33, M22: in a 630 px window, the width beside an agent's terminal, zoom above 100% cut Remove, the tables'
    columns and Confirm. Every real step from 110% to 150% now holds the layout rules there: the zoom is held to what
    the width shows whole. A value's correction wraps at 630 px and Enter confirms it (M23;
    on Records since round 64)."""

    @classmethod
    def setUpClass(cls):
        audit = sample("--audit")
        runs = [(z, zoomed(audit, z)) for z in (110, 120, 130, 140, 150)]

        def one(run):
            z, data = run
            return z, measured(data, visit(VIEWS + HELD), 630, 700)

        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            cls.m = dict(pool.map(one, runs))

    def test_the_layout_rules_hold_at_every_step(self):
        for z, m in self.m.items():
            for tag, _, _ in VIEWS + HELD:
                rules = RULES + (PLAN_RULES if tag in PLAN_TAGS else ())
                with self.subTest(zoom=z, view=tag):
                    found = [i for i in m["issues"] if i.startswith(tag + " ")]
                    got = {rule: int(m.get(f"layout_{tag}_{rule}", "-1")) for rule in rules}
                    self.assertEqual({k: v for k, v in got.items() if v}, {}, found[:6])

    def test_enter_confirms_a_fix(self):
        """Enter in a box does what Confirm does: the fix is saved and the form closes, or the row says why not."""
        steps = """
        function () { rig.clickItem(rig.byName("held-value")); }, 700,
        function () { rig.byName("fix-value").take(false); }, 300,
        function () { rig.enter(); }, 1500,
        function () {
            var held = rig.byName("records-held");
            rig.say("acted", rig.byName("fix-form") === null || held.message !== "");
        },
        """
        m = journey(sample("--audit"), "records", steps, width=630)
        self.assertEqual(m.get("acted"), "true", m)


if __name__ == "__main__":
    unittest.main()
