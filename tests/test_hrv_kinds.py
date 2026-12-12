"""HRV's two kinds never mix (round 26, item 8d, D247): SDNN (hrv_sdnn) and RMSSD (hrv_rmssd) are separate values in
Health, the brief, Copy for your agent, every average, trend and staleness check, and an old kind never stands in for
the other. Synthetic only."""

import json
import os
import tempfile
import unittest

import helpers
import scenarios
from vitruvian import plan_binding
from vitruvian.store import Store


def old_sdnn_and_current_rmssd():
    """SDNN from 90 to 85 days ago, RMSSD for the last 10 days: nothing may ever average the two."""
    rows = scenarios.mockup()
    rows += [helpers.entry("hrv_sdnn", 40.0, scenarios.d(85 + n), "apple_health", unit="ms") for n in range(5)]
    rows += [helpers.entry("hrv_rmssd", 60.0 + n % 3, scenarios.d(1 + n), "whoop", unit="ms") for n in range(10)]
    return rows


class NeverMixedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = helpers.new_home()
        helpers.write_index(cls.home, old_sdnn_and_current_rmssd())
        cls.card, _ = helpers.run(cls.home, "card")
        helpers.run(cls.home, "plan-brief")
        with open(os.path.join(cls.home, "plan-brief.json"), encoding="utf-8") as f:
            cls.brief = json.load(f)

    def test_health_shows_both_kinds_by_name_and_the_old_one_as_old(self):
        rows = {r["id"]: r for r in self.card["health"]["daily"]}
        self.assertEqual((rows["hrv_sdnn"]["label"], rows["hrv_rmssd"]["label"]), ("HRV (SDNN)", "HRV (RMSSD)"))
        self.assertEqual((rows["hrv_sdnn"]["old"], rows["hrv_rmssd"]["old"]), (True, False))
        self.assertEqual(rows["hrv_rmssd"]["mean30"], "61 ms")
        # D514: a row with no reading in 30 days says so, where it showed "—"
        self.assertEqual(rows["hrv_sdnn"]["mean30"], "No data in 30 days")

    def test_the_30_day_average_uses_only_rmssd(self):
        daily = {r["id"]: r for r in self.brief["daily_ideals"]}
        self.assertEqual((daily["hrv_rmssd"]["mean_30_days"], daily["hrv_rmssd"]["readings_30_days"]), ("61 ms", 10))
        self.assertEqual((daily["hrv_sdnn"]["mean_30_days"], daily["hrv_sdnn"]["readings_30_days"]), (None, 0))
        self.assertEqual(daily["hrv_sdnn"]["trend"], "")

    def test_the_brief_says_the_old_kind_is_old(self):
        wear = {r["id"]: r for r in self.brief["wearables_30_days"]}
        self.assertEqual((wear["hrv_sdnn"]["old"], wear["hrv_rmssd"]["old"]), (True, False))

    def test_an_old_kind_never_stands_in_for_the_other(self):
        """A plan may cite RMSSD's 61 ms as its HRV, never the old SDNN's 40 ms."""
        self.assertEqual(plan_binding.check({"summary": "Your HRV averages 61 ms."}, self.brief), [])
        refused = plan_binding.check({"summary": "Your HRV is 40 ms."}, self.brief)
        self.assertTrue(refused, refused)
        refused = plan_binding.check({"summary": "Your HRV (RMSSD) is 40 ms."}, self.brief)
        self.assertTrue(refused, refused)

    def test_with_both_current_each_name_binds_its_own(self):
        rows = scenarios.mockup()
        rows += [helpers.entry("hrv_sdnn", 40.0, scenarios.d(1 + n), "apple_health", unit="ms") for n in range(5)]
        rows += [helpers.entry("hrv_rmssd", 61.0, scenarios.d(1 + n), "whoop", unit="ms") for n in range(5)]
        home = helpers.new_home()
        helpers.write_index(home, rows)
        helpers.run(home, "plan-brief")
        with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
            brief = json.load(f)
        self.assertEqual(plan_binding.check({"summary": "Your HRV (SDNN) is 40 ms."}, brief), [])
        self.assertEqual(plan_binding.check({"summary": "Your HRV (RMSSD) is 61 ms."}, brief), [])
        self.assertTrue(plan_binding.check({"summary": "Your HRV (RMSSD) is 40 ms."}, brief))
        self.assertTrue(plan_binding.check({"summary": "Your HRV (SDNN) is 61 ms."}, brief))

    def test_copy_for_your_agent_keeps_them_apart(self):
        clip = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "clipboard")
        fake = os.path.join(helpers.FIXTURES, "fake-wl-copy")
        env = {"HOME": tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "VITRUVIAN_WL_COPY": fake}
        helpers.run(self.home, "export-copy", env={**env, "VITRUVIAN_CLIP_FILE": clip})
        with open(clip, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("| HRV (RMSSD) | 61 ms |", text)
        self.assertIn("| HRV (SDNN) | No data in 30 days |", text)

    def test_nothing_reads_hrv_without_its_kind(self):
        got, _ = Store(self.home).read_index()
        self.assertFalse(any(e["metric"] == "hrv" for e in got))


if __name__ == "__main__":
    unittest.main()
