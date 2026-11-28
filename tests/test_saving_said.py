"""R27-F5: a print takes seconds (up to the browser's 90), and the window said nothing until it ended. Both PDF buttons
say "Saving the PDF…" the moment they're clicked; the result takes the line when the print ends. Offscreen, on the
sample, with real clicks."""

import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

STEPS = """
        function () { panel.go("%s"); }, 2500,
        function () {
            rig.clickItem(rig.byName("%s"));
            rig.say("at_once", rig.texts().indexOf("Saving the PDF…") >= 0);
        },
        { until: function () { return rig.texts().indexOf("Saved") >= 0 || rig.texts().indexOf("could not") >= 0; } },
        function () { rig.say("then", rig.texts().indexOf("Saving the PDF…") >= 0); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class SavingSaidTest(unittest.TestCase):
    def test_both_buttons_say_it_at_once(self):
        for view, button in (("plan", "plan-pdf"), ("records", "export-pdf")):
            with self.subTest(view=view):
                m = journey(sample(), "", STEPS % (view, button))
                self.assertEqual((m.get("at_once"), m.get("then")), ("true", "false"), m)


if __name__ == "__main__":
    unittest.main()
