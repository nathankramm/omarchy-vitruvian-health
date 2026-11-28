"""A value you typed can be removed, as a document's can (round 33, M15 and M17). A weigh-in of 255 lb confirmed by
mistake read as a 7-day average of 226.1 lb and 14 lb more fat to lose, for a week, and nothing removed it. Records
now lists each value typed at a check-in or a weigh-in in the last 90 days under "Your entries", each with Remove and
Restore. A typed note's line says its values, so two notes on one day tell apart, and a blood-pressure stop says how
to take back a wrong reading. Every value is synthetic."""

import unittest

import helpers
import scenarios
from scenarios import d
from vitruvian import changelog


def records(home, today=None):
    card, _ = helpers.run(home, "--units", "us", "card", **({"today": today} if today else {}))
    return {g["id"]: g for g in card["records"]["groups"]}


def entries_group(home):
    return records(home).get("entries") or {"lines": [], "more": []}


class RemoveEntryTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        rows = scenarios.height_only() + [helpers.entry("weight", 96.2, d(1), "quick")]
        rows += [helpers.entry("weight", 115.7, d(0), "quick")]
        helpers.write_index(self.home, rows)

    def test_each_typed_value_has_its_line(self):
        lines = entries_group(self.home)["lines"]
        self.assertTrue(any(ln["what"] == "Weight 255.1 lb" and ln["remove"] for ln in lines), lines)

    def test_remove_then_restore(self):
        line = next(ln for ln in entries_group(self.home)["lines"] if ln["what"] == "Weight 255.1 lb")
        self.assertTrue(line["proposal"].startswith(changelog.ENTRY))
        out, code = helpers.run(self.home, "undo", line["proposal"])
        self.assertEqual(code, 0, out)
        card, _ = helpers.run(self.home, "--units", "us", "card")
        self.assertEqual(card["body"]["weight"]["you"], "212.1 lb")
        out, code = helpers.run(self.home, "restore", line["proposal"])
        self.assertEqual(code, 0, out)
        card, _ = helpers.run(self.home, "--units", "us", "card")
        self.assertEqual(card["body"]["weight"]["you"], "255.1 lb")

    def test_an_import_or_a_document_is_not_an_entry(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only() + [helpers.entry("weight", 90.0, d(1), "apple_health")])
        self.assertEqual(entries_group(home)["lines"], [])


class StopWayBackTest(unittest.TestCase):
    def test_the_stop_names_records(self):
        from test_notes import bp

        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup() + bp(0, 188, 124))
        card, _ = helpers.run(home, "card")
        said = " ".join(card["health"]["notes"])
        self.assertIn("remove it in Records", said)


if __name__ == "__main__":
    unittest.main()
