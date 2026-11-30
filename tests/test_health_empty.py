"""Round 51, a stranger's first install: Health with no daily data said "An Apple Health or Health Connect export adds
resting heart rate, HRV, sleep, steps and blood pressure.", so to someone with a WHOOP export, the one they had, Daily
read as if it would stay empty. The line names every export that fills Daily and what each adds (README: Apple Health,
Health Connect, WHOOP export)."""

import os
import tempfile
import unittest

import helpers
import scenarios
from test_seamless import HAS_SHELL, NEEDS, journey

LINE = (
    "No daily data yet. An Apple Health or Health Connect export adds resting heart rate, HRV, sleep, steps and blood "
    "pressure; a WHOOP export adds resting heart rate, HRV and sleep."
)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class EmptyDailyTest(unittest.TestCase):
    def test_the_empty_line_names_every_export_that_fills_daily(self):
        home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "home")
        os.makedirs(home)
        helpers.write_index(home, scenarios.height_only())
        steps = """
        { wait: "No daily data yet" },
        function () { rig.say("line", rig.byText("No daily data yet").text); },
        """
        m = journey(home, "health", steps)
        self.assertEqual(m["line"], LINE)


if __name__ == "__main__":
    unittest.main()
