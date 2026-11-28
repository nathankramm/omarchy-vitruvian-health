"""One source a day covers documents too (round 26, item 8c, D248): a daily value read from a document (a CSV through
the agent) and the same day from a native import never count twice, and the day takes the native import's."""

import json
import os
import unittest

import helpers
import scenarios


def entries():
    rows = scenarios.mockup()
    for day in (20, 21, 22):
        rows.append(
            helpers.entry(
                "resting_hr", 60.0, f"2026-10-{day}", "whoop", unit="bpm", key=f"whoop|resting_hr|2026-10-{day}|"
            )
        )
    for day in (21, 22, 23):
        doc = {"sha256": "c" * 64, "name": "physiological_cycles.csv"}
        rows.append(helpers.entry("resting_hr", 70.0, f"2026-10-{day}", "document", unit="bpm", doc=doc, proposal="P1"))
    return rows


class DocumentAndImportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = helpers.new_home()
        helpers.write_index(cls.home, entries())
        cls.card, _ = helpers.run(cls.home, "card")
        helpers.run(cls.home, "plan-brief")
        with open(os.path.join(cls.home, "plan-brief.json"), encoding="utf-8") as f:
            cls.brief = json.load(f)

    def test_each_day_once_and_the_import_wins_its_days(self):
        """Oct 20–22 from WHOOP's own export (60), Oct 23 from the document alone (70): (60 × 3 + 70) / 4 = 62.5."""
        row = next(r for r in self.card["health"]["daily"] if r["id"] == "resting_hr")
        self.assertEqual(row["mean30"], "63 bpm")
        daily = next(r for r in self.brief["daily_ideals"] if r["id"] == "resting_hr")
        self.assertEqual((daily["mean_30_days"], daily["readings_30_days"]), ("63 bpm", 4))

    def test_a_document_still_wins_a_measurement(self):
        """Only daily values prefer the import: a document's weight still beats an export's that day (§5.3)."""
        home = helpers.new_home()
        doc = {"sha256": "d" * 64, "name": "visit.pdf"}
        rows = scenarios.height_only() + [
            helpers.entry("weight", 95.0, "2026-10-28", "apple_health", key="weight|2026-10-28T07:00:00-05:00|Scale"),
            helpers.entry("weight", 90.0, "2026-10-28", "document", doc=doc, proposal="P2"),
        ]
        helpers.write_index(home, rows)
        card, _ = helpers.run(home, "card")
        self.assertEqual(card["body"]["weight"]["you"], "198.4 lb")


if __name__ == "__main__":
    unittest.main()
