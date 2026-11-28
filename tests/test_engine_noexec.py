"""The window's engine runs where its script can't be executed (round 33, F-5). In a home mounted noexec, or a copy
of the plugin that lost bin/vitruvian's exec bit, the engine never started: the window showed only "Vitruvian", no tabs
and no word, and the bar stayed its usual color. The window runs the script with bash, which needs only to read it.
Offscreen, through tools/journey-bench.sh, with the bench's own copy's exec bit taken away."""

import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

STEPS = """
        { wait: "Body" },
        function () {
            var bin = Qt.resolvedUrl("plugin/bin/vitruvian").toString().replace("file://", "");
            rig.run(["chmod", "a-x", bin]);
        }, 800,
        function () {
            panel.run(["card"], function (r) { rig.say("answered", r !== null && r.schema !== undefined); });
        },
        2500,
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class NoExecTest(unittest.TestCase):
    def test_the_engine_answers_with_no_exec_bit(self):
        m = journey(sample(), "body", STEPS)
        self.assertEqual(m.get("answered"), "true", m)


if __name__ == "__main__":
    unittest.main()
