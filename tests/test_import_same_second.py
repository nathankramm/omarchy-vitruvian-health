"""Round 30, D2-6: two weigh-ins or blood pressures from one source in the same second gave two candidates one key, so
every later import of the same file said "Updated 2 values", appended two more lines and changed which reading stood.
One key is one reading: the export's last for that second, the same each time, so a re-import changes nothing. Every
export is synthetic."""

import unittest

import helpers
import scenarios
from test_apple_health import HK, entries, make_zip, rec, run_import

AT = "2026-10-20 07:00:00 -0500"


class SameSecondTest(unittest.TestCase):
    def test_a_reimport_changes_nothing(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        path = make_zip(
            [
                rec(HK + "BodyMass", "80", AT, unit="kg", source="Scale"),
                rec(HK + "BodyMass", "85.5", AT, unit="kg", source="Scale"),
                rec(HK + "BloodPressureSystolic", "128", AT, unit="mmHg", source="Cuff"),
                rec(HK + "BloodPressureSystolic", "141", AT, unit="mmHg", source="Cuff"),
            ]
        )
        out, code = run_import(home, path)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["added"], 2, out)
        for _ in range(3):
            out, code = run_import(home, path)
            self.assertEqual(code, 0, out)
            self.assertEqual((out["added"], out["updated"]), (0, 0), out)
        self.assertEqual([e["value"] for e in entries(home, "weight")], [85.5])
        self.assertEqual([e["value"] for e in entries(home, "bp_systolic")], [141.0])


if __name__ == "__main__":
    unittest.main()
