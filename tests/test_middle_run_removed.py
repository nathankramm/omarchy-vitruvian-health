"""Round 38, B-5 (R30-B-7): three exports bring one day's resting heart rate as 60, then 68, then 75. Removing the
middle run left 60 live beside 75, and Records counted the first export's value again. Every export is synthetic."""

import datetime as dt
import unittest

import helpers
import scenarios
import test_import_remove as tir
from vitruvian.record import Record
from vitruvian.store import Store


class MiddleRunRemovedTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.mockup())
        for bpm in (60, 68, 75):
            path = tir.ah.make_zip([tir.hr(22, bpm)])
            self.assertEqual(helpers.run(self.home, "import-apple-health", path)[1], 0)
        self.first, self.middle, self.last = reversed([r["proposal"] for r in tir.runs(self.home)])

    def live(self):
        entries, _ = Store(self.home).read_index()
        return sorted(e["value"] for e in Record(entries, dt.date(2026, 10, 30)).entries if e["metric"] == "resting_hr")

    def test_the_newest_stays_the_only_one(self):
        self.assertEqual(helpers.run(self.home, "undo", self.middle)[1], 0)
        self.assertEqual(self.live(), [75])
        what = {r["proposal"]: r["what"] for r in tir.runs(self.home)}
        self.assertEqual(what[self.first], "0 values")

    def test_each_removed_in_turn_gives_back_the_one_before(self):
        helpers.run(self.home, "undo", self.middle)
        helpers.run(self.home, "undo", self.last)
        self.assertEqual(self.live(), [60])
        helpers.run(self.home, "restore", self.middle)
        self.assertEqual(self.live(), [68])
        helpers.run(self.home, "restore", self.last)
        self.assertEqual(self.live(), [75])


if __name__ == "__main__":
    unittest.main()
