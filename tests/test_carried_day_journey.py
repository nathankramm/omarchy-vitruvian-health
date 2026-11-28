"""Round 42, B2 (R38-B-2 again), as its review reproduced it in the window: a weight left at its question on Nov 20
waits; on Nov 26 Start check-in shows it, Enter, Enter and Esc keep it, and it was saved dated Nov 26. It is saved under
the day it was taken, however it is confirmed. Offscreen, on the sample, two days as two journeys over one record."""

import json
import os
import tempfile
import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

LEFT_AT_ITS_QUESTION = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.type("150"); rig.enter(); },
        { until: function () { return rig.ci().message.indexOf("Press Enter to keep it.") >= 0; }, tries: 40 },
        function () { rig.esc(); }, 2500, function () { rig.say("notice", panel.notice); },
"""
CONFIRMED_LATER = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        1500,
        function () { rig.say("box", rig.ci().field(0).text); rig.enter(); },
        { until: function () { return rig.ci().message.indexOf("Press Enter to keep it.") >= 0; }, tries: 40 },
        function () { rig.say("asked", rig.ci().message); rig.enter(); }, 1500,
        function () { rig.esc(); }, 3000,
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class CarriedReadingKeepsItsDayTest(unittest.TestCase):
    def test_a_weight_kept_on_nov_20_is_saved_as_nov_20s(self):
        keep = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "day1")
        m = journey(
            sample("--today", "2026-11-20"),
            "checkin",
            LEFT_AT_ITS_QUESTION,
            env={"VITRUVIAN_TODAY": "2026-11-20", "KEEP_WORK": keep},
        )
        self.assertIn("Weight waits for you.", m["notice"])
        later = os.path.join(os.path.dirname(keep), "day2")
        m = journey(
            keep + ".data", "checkin", CONFIRMED_LATER, env={"VITRUVIAN_TODAY": "2026-11-26", "KEEP_WORK": later}
        )
        self.assertEqual(m["box"], "150")
        # asked about its own day's last reading, then saved under that day
        self.assertIn("on Nov 20", m["asked"])
        with open(later + ".data/index.jsonl", encoding="utf-8") as f:
            weights = [e for e in map(json.loads, f) if e.get("metric") == "weight" and e.get("source") == "checkin"]
        self.assertEqual([(e["date"][:10], e["orig"]["readings"]) for e in weights[-1:]], [("2026-11-20", ["150"])])


if __name__ == "__main__":
    unittest.main()
