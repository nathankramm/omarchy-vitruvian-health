"""The address notice survives Make a plan (round 33, G-7). On the first-time path, Make a plan opens Your setup, and
its Save starts the plan; the sentence saying an address was left out was reported, then cleared when the window went
to the Plan tab, so what the person typed was cut with no word. It now stands beside Make a plan once the tab is up.
Offscreen, through tools/journey-bench.sh, Panel's own save-then-plan path. The setup is synthetic."""

import json
import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

SETUP = {
    "where": {"kind": "home", "place": "12 Main Street, Springfield IL 62701"},
    "equipment": {"barbell_rack": True, "bench_flat": True, "dumbbells": {"weights": "5–50"}},
    "days_per_week": 4,
    "minutes_per_session": 60,
    "limits": "",
    "experience": {"level": "3+", "note": ""},
}
STEPS = """
        { wait: "Plan" },
        function () { panel.startAfterSave = true; panel.saveSetup(THE_SETUP, function () {}); }, 4000,
        function () {
            rig.say("view", panel.view);
            rig.say("result", panel.result ? panel.result.text : "");
        },
""".replace("THE_SETUP", json.dumps(SETUP))


@unittest.skipUnless(HAS_SHELL, NEEDS)
class NoticeTest(unittest.TestCase):
    def test_the_notice_stands_on_the_plan_tab(self):
        m = journey(sample(), "plan", STEPS)
        self.assertEqual(m["view"], "plan")
        self.assertIn("address", m["result"].lower(), m)


if __name__ == "__main__":
    unittest.main()
