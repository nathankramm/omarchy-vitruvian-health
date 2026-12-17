"""Round 64's shots: in Records, a value that waits and its date share one cell beside its name. A converted value
("6.4 mmol/L → 115 mg/dL") left no room for its date, which wrapped to a line of its own under a three-line name, a
gap above it. The date now stays beside its value, or goes under it, never left of it. Offscreen, through
tools/journey-bench.sh, on the maximal audit sample at 1100 and 760 px. Every value is synthetic."""

import datetime as dt
import json
import os
import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

MEASURE = """
        { until: function () { return rig.allNamed("held-row").length > 0; } },
        600,
        function () {
            var at = function (it) { return it.mapToItem(rig.win.contentItem, 0, 0); };
            var rows = rig.allNamed("held-row"), left = 0, gaps = 0, under = 0;
            rows.forEach(function (row) {
                var cell = rig.within(row, "held-cell")[0], date = rig.within(row, "held-date")[0];
                var value = cell.children.filter(function (c) { return c.visible && c !== date; })[0];
                var v = at(value), d = at(date);
                if (d.x < v.x - 1) left += 1;
                if (d.y > v.y + value.height + cell.spacing + 1) gaps += 1;
                if (d.y > v.y + 1) under += 1;
            });
            rig.say("rows", rows.length);
            rig.say("left", left);
            rig.say("gaps", gaps);
            rig.say("under", under);
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class HeldDatesTest(unittest.TestCase):
    def test_a_date_stays_beside_or_under_its_value(self):
        data = sample("--audit")
        for width in (1100, 760):
            with self.subTest(width=width):
                m = journey(data, "records", MEASURE, width=width)
                self.assertNotIn("miss", m, m.get("miss"))
                self.assertGreater(int(m["rows"]), 5, m)
                self.assertEqual((m["left"], m["gaps"]), ("0", "0"), m)
                # the converted values, at least, put their date under the value
                self.assertGreater(int(m["under"]), 0, m)


WHY = """
        { until: function () { return rig.allNamed("held-why").length > 0; } },
        600,
        function () {
            var wrapped = 0, off = [];
            rig.allNamed("held-why").forEach(function (why) {
                if (why.lineCount > 1) wrapped += 1;
                var line = rig.baselineOf(why);
                rig.allNamed("held-drop").forEach(function (b) {
                    if (b.parent !== why.parent) return;
                    var by = rig.baselineOf(b) - line;
                    if (Math.abs(by) > 0.5) off.push(why.text + ": " + by.toFixed(1));
                });
            });
            rig.say("wrapped", wrapped);
            rig.say("off", off.join(" | "));
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class WrappedReasonTest(unittest.TestCase):
    def test_a_reason_that_wraps_keeps_its_first_line_level_with_its_buttons(self):
        """Round 74: beside a terminal a long reason takes two lines, and sat 1 px above its ✓ and ✗ ("Weight 199.77 →
        312.4 lb since Dec 16: check it was read right."). Here every row's date changed after its check, so each waits
        with a reason that wraps."""
        data = sample("--audit")
        path = os.path.join(data, "proposal.json")
        with open(path, encoding="utf-8") as f:
            proposal = json.load(f)
        day = (dt.date.today() - dt.timedelta(days=20)).strftime("%B %d, %Y")
        for row in proposal["rows"]:
            row["date_as_written"] = day
        with open(path, "w", encoding="utf-8") as f:
            json.dump(proposal, f)
        m = journey(data, "records", WHY, width=600)
        self.assertNotIn("miss", m, m.get("miss"))
        self.assertGreater(int(m["wrapped"]), 0, m)
        self.assertEqual(m["off"], "", m)


if __name__ == "__main__":
    unittest.main()
