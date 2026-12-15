"""A dropped file whose name isn't UTF-8 is answered (round 30, D1-16). Its URL carries percent bytes that
decodeURIComponent throws on, so the drop did nothing and said nothing. The path is read byte for byte instead, and
the engine answers it as any file it can't find or read. Offscreen, through tools/journey-bench.sh."""

import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

STEPS = """
        { wait: "Body" },
        function () {
            var path = panel.droppedPath("file:///nowhere/caf%E9%20lab.pdf");
            rig.say("path", path);
            panel.dropped([path]);
        },
        { until: function () { return panel.dropAsk !== null; } },
        function () { panel.confirmDrop(); }, 2500,
        function () { rig.say("result", panel.result ? panel.result.text : (panel.notice || "")); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class DropNameTest(unittest.TestCase):
    def test_a_latin1_name_is_answered(self):
        m = journey(sample(), "body", STEPS)
        self.assertEqual(m["path"], "/nowhere/café lab.pdf")
        self.assertNotEqual(m["result"], "", m)


if __name__ == "__main__":
    unittest.main()
