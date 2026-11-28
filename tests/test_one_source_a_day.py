"""A day takes one source per metric (round 26, round 25's per-night rule for daily values): a value that reached two
apps is never averaged with itself or counted twice. Synthetic exports only."""

import unittest

import helpers
import scenarios
import test_apple_health as ah
from vitruvian import store

HR = ah.HK + "RestingHeartRate"
HRV = ah.HK + "HeartRateVariabilitySDNN"


def values(home, metric):
    got, _ = store.Store(home).read_index()
    return sorted((e["date"], e["value"]) for e in got if e["metric"] == metric)


class AppleTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def test_resting_heart_rate_takes_one_source_a_day(self):
        """Apple Health holding a watch's and a band's resting heart rate: the day takes one, never their average."""
        lines = [
            ah.rec(HR, "50", f"2026-10-{d} 07:00:00 -0500", unit="count/min", source="Apple Watch")
            for d in (20, 21, 22)
        ]
        lines.append(ah.rec(HR, "70", "2026-10-22 08:00:00 -0500", unit="count/min", source="WHOOP"))
        helpers.run(self.home, "import-apple-health", ah.make_zip(lines))
        self.assertEqual(dict(values(self.home, "resting_hr"))["2026-10-22"], 50)

    def test_a_day_only_one_source_brought_keeps_it(self):
        lines = [ah.rec(HR, "50", "2026-10-20 07:00:00 -0500", unit="count/min", source="Apple Watch")]
        lines.append(ah.rec(HR, "70", "2026-10-21 08:00:00 -0500", unit="count/min", source="WHOOP"))
        helpers.run(self.home, "import-apple-health", ah.make_zip(lines))
        self.assertEqual(values(self.home, "resting_hr"), [("2026-10-20", 50), ("2026-10-21", 70)])

    def test_hrv_takes_one_source_a_day(self):
        lines = [ah.rec(HRV, "40", f"2026-10-{d} 03:00:00 -0500", unit="ms", source="Apple Watch") for d in (20, 21)]
        lines.append(ah.rec(HRV, "90", "2026-10-21 04:00:00 -0500", unit="ms", source="Other app"))
        helpers.run(self.home, "import-apple-health", ah.make_zip(lines))
        self.assertEqual(values(self.home, "hrv_sdnn"), [("2026-10-20", 40), ("2026-10-21", 40)])


if __name__ == "__main__":
    unittest.main()
