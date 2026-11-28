"""HRV (round 25, the owner's first day of real use): Apple Health keeps only SDNN, and WHOOP measures RMSSD and never
writes HRV to Apple Health, so an HRV from years ago read as current. An HRV past twice its 30-day window now reads as
old (D185's attention color), Definitions says where each HRV comes from, and the dead WHOOP relabel is gone."""

import datetime as dt
import unittest

import helpers
import scenarios
from test_apple_health import make_zip, rec, run_import
from vitruvian import retest, store

TODAY = dt.date(2026, 10, 30)


def ago(n):
    return (TODAY - dt.timedelta(days=n)).isoformat()


def hrv_row(days_ago):
    home = helpers.new_home()
    rows = scenarios.height_only() + [helpers.entry("hrv_sdnn", 48.0, ago(days_ago), "apple_health", "ms")]
    helpers.write_index(home, rows)
    card, _ = helpers.run(home, "card")
    return next(r for r in card["health"]["daily"] if r["id"] == "hrv_sdnn")


class OldHrvTest(unittest.TestCase):
    def test_years_old_reads_old(self):
        self.assertTrue(hrv_row(800)["old"])

    def test_the_limit_is_twice_the_window(self):
        self.assertEqual(retest.HRV_DAYS, 60)
        self.assertFalse(hrv_row(60)["old"])
        self.assertTrue(hrv_row(61)["old"])

    def test_every_daily_row_has_old(self):
        home = helpers.new_home()
        rows = scenarios.height_only() + [helpers.entry("resting_hr", 58.0, ago(400), "apple_health", "bpm")]
        helpers.write_index(home, rows)
        card, _ = helpers.run(home, "card")
        self.assertTrue(all(r["old"] is False for r in card["health"]["daily"]))


class WhereHrvComesFromTest(unittest.TestCase):
    def test_definitions_says_so(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        card, _ = helpers.run(home, "card")
        text = str(card["reference"])
        self.assertIn("Apple Health keeps HRV as SDNN. A WHOOP or Health Connect export carries RMSSD", text)
        self.assertIn("From a WHOOP export, a Health Connect export, or a ring or band that reports RMSSD", text)

    def test_an_export_named_whoop_is_still_sdnn(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        z = make_zip(
            [
                rec(
                    "HKQuantityTypeIdentifierHeartRateVariabilitySDNN",
                    "52",
                    "2026-10-28 03:00:00 -0500",
                    unit="ms",
                    source="WHOOP",
                )
            ]
        )
        out, code = run_import(home, z)
        self.assertEqual(code, 0, out)
        # round 29: no Apple Watch wrote it, so it waits in Review first, and Confirm saves it as SDNN
        review = helpers.run(home, "card")[0]["review"]
        out, code = helpers.run(home, "approve", review["id"], "1", "--via", "window")
        self.assertEqual(code, 0, out)
        metrics = {e["metric"] for e in store.Store(home).read_index()[0] if e["metric"].startswith("hrv")}
        self.assertEqual(metrics, {"hrv_sdnn"})


if __name__ == "__main__":
    unittest.main()
