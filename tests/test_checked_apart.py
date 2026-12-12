"""Round 66, item 2 (round 65's report, item 6): the Plan tab's "Checked by Vitruvian: each exercise's equipment is in
your setup · the calorie and protein figures stated are in your ranges" was a line of pieces, whose dot shows only
while both pieces share a line: wrapped, the two claims read as one run-on sentence. A semicolon now sets them apart
in the engine's own line, so they stand apart at every width, on the tab, the plan PDF and plan-check's answer alike.
The claims themselves are D375's, unchanged. Every record is synthetic."""

import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample
from vitruvian import plan

EQUIPMENT = "each exercise's equipment is in your setup"


class TheClaimsStandApartTest(unittest.TestCase):
    def test_a_semicolon_sets_the_claims_apart(self):
        figures = "the calorie and protein figures stated are in your ranges"
        self.assertEqual(plan.CHECKED_LINE, f"Checked by Vitruvian: {EQUIPMENT}; {figures}")
        protein = "the protein figures stated are in your range"
        self.assertEqual(plan.CHECKED_PROTEIN, f"Checked by Vitruvian: {EQUIPMENT}; {protein}")

    def test_no_checked_line_joins_claims_by_a_dot_a_wrap_can_drop(self):
        for line in plan.CHECKED_LINES:
            with self.subTest(line=line):
                self.assertNotIn("·", line)

    def test_the_lines_with_one_claim_are_unchanged(self):
        self.assertEqual(plan.CHECKED_EQUIPMENT, f"Checked by Vitruvian: {EQUIPMENT}")
        figures = "Checked by Vitruvian: the calorie and protein figures stated are in your ranges"
        self.assertEqual(plan.CHECKED_FIGURES, figures)


PAINTED = """
        function () { panel.go("plan"); }, 2500,
        function () {
            var line = rig.byName("plan-checked");
            rig.say("shown", line !== null && rig.shownChain(line));
            rig.say("pieces", line !== null && line.joinedLine === true);
            rig.say("text", line !== null ? rig.plainOf(line.text) : "");
            rig.say("lines", line !== null && line.lineCount !== undefined ? line.lineCount : 0);
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class TheTabPaintsTheLineWholeTest(unittest.TestCase):
    """At 760 px the line wraps: painted as one text, its semicolon stays on whichever line it falls."""

    @classmethod
    def setUpClass(cls):
        cls.narrow = journey(sample(), "plan", PAINTED, width=760, height=760)

    def test_it_is_one_text_with_its_semicolon(self):
        m = self.narrow
        self.assertEqual((m.get("shown"), m.get("pieces"), m.get("text")), ("true", "false", plan.CHECKED_LINE))

    def test_it_wraps_at_760(self):
        self.assertGreaterEqual(int(self.narrow.get("lines") or 0), 2)
