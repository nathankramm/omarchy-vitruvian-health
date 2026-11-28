"""Round 44, F5, as its check reproduced it in the window with real keys and clicks: weight 150 kept with Enter, waist
37 in, then Weight reopened from the side list and Esc, which saved the waist alone ("Weight was not saved. Check and
press Enter, then Esc to save."); the waist was then clicked in the side list and corrected to 36 in. A tab or a close
dropped the 36 and said "Your check-in so far is saved": a leave counted the waist as saved because a reading of it
was in the record under the check-in's id, whatever it now read. A site counts as saved only when that exact reading
is there, so every way out saves the correction. Offscreen, on the sample (Nov 26), in the Loader rig."""

import json
import os
import unittest

import helpers
from helpers import entry
from test_confirm_journeys import LEAVES, TODAY
from test_seamless import HAS_SHELL, NEEDS, journey, sample

CORRECTED = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () {
            rig.memo.fill = function (i, text) {
                var c = rig.ci(); c.field(i).take(); rig.key(Qt.Key_A, Qt.ControlModifier); rig.type(text);
            };
            rig.type("150"); rig.enter();
        },
        { until: function () { return rig.ci().message.indexOf("Press Enter to keep it.") >= 0; }, tries: 40 },
        function () { rig.enter(); },
        { until: function () { return rig.ci().site && rig.ci().site.id === "waist"; }, tries: 40 },
        function () { rig.memo.fill(0, "37"); rig.memo.fill(1, "37"); rig.enter(); },
        { until: function () { return rig.ci().site && rig.ci().site.id !== "waist"; }, tries: 40 },
        function () { rig.clickItem(rig.byName("site-weight")); },
        { until: function () { return rig.ci().site && rig.ci().site.id === "weight"; }, tries: 40 },
        600,
        function () { rig.esc(); },
        { until: function () { return rig.ci() === null || rig.ci().message.indexOf("not saved") >= 0; }, tries: 60 },
        function () { rig.say("partial", rig.ci() ? rig.ci().message : "closed"); },
        function () { rig.clickItem(rig.byName("site-waist")); },
        { until: function () { return rig.ci().site && rig.ci().site.id === "waist"; }, tries: 40 },
        600,
        function () { rig.memo.fill(0, "36"); rig.memo.fill(1, "36"); rig.enter(); },
        { until: function () { return rig.ci().site && rig.ci().site.id !== "waist"; }, tries: 40 },
        1000,
"""
# 36 in, the waist as last read
WAIST_CM = 91.44


SITES = [{"id": "weight", "label": "Weight"}, {"id": "waist", "label": "Waist"}]
WEIGHT = {"readings": ["150"], "unit": "lb"}


def draft(values):
    return {"values": values, "pending": {}, "confirm": [], "sites": SITES, "index": 0, "typed": [""]}


class TheEnginesLeaveTest(unittest.TestCase):
    """The same path as the window's calls: the window's save writes the waist alone, the waist is corrected and kept
    again, and the check-in is left."""

    def test_a_leave_saves_the_correction_and_never_the_same_reading_twice(self):
        home = helpers.new_home()
        helpers.write_index(
            home, [entry("height", 180.0, "2026-10-01", "onboarding"), entry("weight", 90.6, "2026-11-20")]
        )
        run = lambda *a: helpers.run(home, *a, today="2026-11-26")  # noqa: E731
        first = {"weight": WEIGHT, "waist": {"readings": ["37", "37"], "unit": "in"}}
        run("checkin-draft", "keep", json.dumps({"id": "D", "draft": draft(first)}))
        # the window's Esc sends both: the weight, 150 lb after 90.6 kg, is asked about and the waist is saved alone
        out, _ = run("checkin-save", json.dumps({"values": first, "confirm": [], "draft_id": "D"}))
        self.assertEqual(out["saved"], ["waist"], out)
        fixed = {"weight": WEIGHT, "waist": {"readings": ["36", "36"], "unit": "in"}}
        run("checkin-draft", "keep", json.dumps({"id": "D", "draft": draft(fixed)}))
        out, _ = run("checkin-draft", "leave", json.dumps({"id": "D", "draft": draft(fixed)}))
        self.assertIn("waist", out["saved"])
        with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
            waists = [e["value"] for e in map(json.loads, f) if e["metric"] == "waist"]
        self.assertEqual(waists, [93.98, WAIST_CM])
        # left again unchanged, nothing is saved twice
        out, _ = run("checkin-draft", "leave", json.dumps({"id": "D", "draft": draft({"waist": fixed["waist"]})}))
        with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
            self.assertEqual(sum(1 for e in map(json.loads, f) if e["metric"] == "waist"), 2)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class ACorrectionAfterAPartialSaveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sample("--today", "2026-11-26")

    def left(self, how):
        m = journey(self.data, "checkin", CORRECTED + LEAVES[how], env=TODAY)
        self.assertTrue(m["partial"].startswith("Weight was not saved."), m)
        self.assertAlmostEqual(float(m["saved_waist"]), WAIST_CM, places=2, msg=m)
        self.assertNotIn("Waist waits", m["notice"])

    def test_esc_saves_the_correction(self):
        self.left("esc")

    def test_a_tab_saves_the_correction(self):
        self.left("tab")

    def test_a_close_saves_the_correction(self):
        self.left("close")

    def test_the_panel_unloaded_saves_the_correction(self):
        self.left("unload")


if __name__ == "__main__":
    unittest.main()
