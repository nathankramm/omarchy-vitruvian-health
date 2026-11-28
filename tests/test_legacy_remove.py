"""A document saved before proposals had ids has Remove and Restore too (round 30, B-9). Records lists it by its
sha256, as before, so its line has always been one document; its Remove had no id to go by, so it had none."""

import datetime as dt
import unittest

import helpers
import scenarios
from vitruvian import store
from vitruvian.record import Record

SHA = "ab" * 32
KEY = "sha:" + SHA


def legacy(metric, value, unit):
    doc = {"sha256": SHA, "name": "old lab.pdf", "path": f"docs/{SHA}.pdf"}
    return helpers.entry(metric, value, "2026-09-01", source="document", unit=unit, doc=doc)


def lab_line(home):
    card, _ = helpers.run(home, "card")
    labs = next(g for g in card["records"]["groups"] if g["id"] == "labs")
    return next(ln for ln in labs["lines"] if ln["name"] == "old lab.pdf")


def live_labs(home):
    entries, _ = store.Store(home).read_index()
    return sorted(e["metric"] for e in Record(entries, dt.date(2026, 10, 30)).entries if e["source"] == "document")


class LegacyDocumentTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(
            self.home, scenarios.height_only() + [legacy("ldl_c", 104, "mg/dL"), legacy("hdl_c", 52, "mg/dL")]
        )

    def test_its_line_offers_remove(self):
        line = lab_line(self.home)
        self.assertEqual((line["proposal"], line["remove"], line["remove_ask"]), (KEY, True, "Remove 2 values?"))

    def test_remove_then_restore(self):
        out, code = helpers.run(self.home, "undo", KEY)
        self.assertEqual((code, out["undone"]), (0, 2), out)
        self.assertEqual(live_labs(self.home), [])
        line = lab_line(self.home)
        self.assertEqual((line["removed"], line["proposal"]), (True, KEY))
        out, code = helpers.run(self.home, "restore", KEY)
        self.assertEqual((code, out["restored"]), (0, 2), out)
        self.assertEqual(live_labs(self.home), ["hdl_c", "ldl_c"])

    def test_forget_after_remove(self):
        helpers.run(self.home, "undo", KEY)
        out, code = helpers.run(self.home, "forget", KEY)
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
