"""A finished import's line is painted once (round 30, G-10; round 33's G-14). After an import, "Imported n new
values" stood twice under Records' header for about 20 seconds: the result reported where the import started, and the
activity line saying the same. The result stands aside while the activity line says it. Offscreen, through
tools/journey-bench.sh, on the sample, whose last import finished."""

import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

STEPS = """
        { wait: "Imported 120 new values" },
        function () { panel.report("records", "top", "Imported 120 new values", true); }, 600,
        function () {
            var shown = rig.texts().split(" | ").filter(function (t) { return t === "Imported 120 new values"; });
            rig.say("shown", shown.length);
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class OnceTest(unittest.TestCase):
    def test_the_line_stands_once(self):
        m = journey(sample(), "records", STEPS)
        self.assertEqual(m.get("shown"), "1", m)


if __name__ == "__main__":
    unittest.main()
