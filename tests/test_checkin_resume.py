"""Round 40, G-6: a second Start check-in the same day opened on Weight with nothing marked done, though the readings
were saved minutes before; nothing said where to resume. Each site with a reading of today's is marked done now, and
the check-in starts at the first without one. Offscreen, on the sample, with real keys and clicks; every value is
synthetic."""

import datetime as dt
import unittest

import helpers
from test_seamless import HAS_SHELL, NEEDS, journey, sample

TODAY = dt.date.today().isoformat()

STEPS = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.say("first", rig.ci().site.id); rig.type("199.8"); rig.enter(); }, 1500,
        function () { rig.say("second", rig.ci().site.id); rig.type(rig.ci().site.last.split(" ")[0]); rig.enter(); },
        1500,
        function () { rig.esc(); }, 2500,
        function () { rig.click("Start check-in", true); },
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; }, tries: 40 },
        function () {
            rig.say("resumed", rig.ci().site.id);
            rig.say("weight_mark", rig.byName("site-weight").text);
            rig.say("waist_mark", rig.byName("site-waist").text);
        },
"""


class SavedTodayTest(unittest.TestCase):
    def test_the_card_marks_a_reading_of_today(self):
        home = sample()
        today = helpers.run(home, "card", today=TODAY)[0]["checkin"]["sites"]
        self.assertFalse(any(s["saved_today"] for s in today))
        helpers.run(
            home,
            "--units",
            "us",
            "checkin-save",
            '{"values": {"weight": {"readings": ["199.8"], "unit": "lb"}}}',
            today=TODAY,
        )
        marked = {s["id"]: s["saved_today"] for s in helpers.run(home, "card", today=TODAY)[0]["checkin"]["sites"]}
        self.assertTrue(marked["weight"])
        self.assertFalse(marked["waist"])


@unittest.skipUnless(HAS_SHELL, NEEDS)
class ResumeTest(unittest.TestCase):
    def test_a_second_check_in_starts_past_what_was_saved(self):
        m = journey(sample(), "checkin", STEPS)
        self.assertEqual((m["first"], m["second"]), ("weight", "waist"), m)
        self.assertEqual(m["resumed"], "neck", m)
        self.assertTrue(m["weight_mark"].startswith("✓ "), m)
        self.assertTrue(m["waist_mark"].startswith("✓ "), m)


if __name__ == "__main__":
    unittest.main()
