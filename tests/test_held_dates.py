"""Round 64's shots: in Records, a value that waits and its date share one cell beside its name. A converted value
("6.4 mmol/L → 115 mg/dL") left no room for its date, which wrapped to a line of its own under a three-line name, a
gap above it. The date now stays beside its value, or goes under it, never left of it. Offscreen, through
tools/journey-bench.sh, on the maximal audit sample at 1100 and 760 px. Every value is synthetic."""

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


if __name__ == "__main__":
    unittest.main()
