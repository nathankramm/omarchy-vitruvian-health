"""R27-D7 (round 33, D2-1; round 35's KNOWN): a crafted export a few hundred KB in size took gigabytes to read and wrote
gigabytes into the append-only index: 3,000,000 identical weigh-ins were each saved, one 256 MB attribute took 1.5 GB,
and an entity grown behind padding slipped expat's guard. The same reading twice is now one, what one export may keep
is bounded (a reading past it counted, never kept), a megabyte with no tag is a damaged file, and an entity declaration
(Apple's DTD has none) refuses the export. Every export is synthetic."""

import datetime as dt
import os
import unittest
import zipfile

import helpers
import scenarios
from test_apple_health import HK, entries, make_zip, rec, run_import
from vitruvian import imports


def _apple(xml):
    path = make_zip([])
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("apple_health_export/export.xml", xml)
    return path


HEAD = '<?xml version="1.0" encoding="UTF-8"?>\n'
WEIGH_IN = rec(HK + "BodyMass", "200", "2026-10-20 07:00:00 -0500", unit="lb", source="Scale")


class CollectorTest(unittest.TestCase):
    def test_the_same_reading_twice_is_one(self):
        col = imports.Collector()
        start = dt.datetime(2026, 10, 20, 7, tzinfo=dt.UTC)
        for _ in range(1000):
            col.add_every("weight", start, 90.0, "kg", "Scale")
        self.assertEqual(len(col.every), 1)

    def test_what_one_export_keeps_is_bounded(self):
        col = imports.Collector()
        start = dt.datetime(2026, 10, 20, 7, tzinfo=dt.UTC)
        for n in range(imports.MAX_READINGS + 5):
            col.add_every("weight", start + dt.timedelta(seconds=n), 90.0, "kg", "Scale")
        self.assertEqual(len(col.every), imports.MAX_READINGS)
        for _ in range(imports.MAX_A_DAY + 5):
            col.add_resting(start.date(), "Watch", 60, "bpm")
            col.add_hrv("hrv_sdnn", start.date(), "Watch", 50, "ms")
        self.assertEqual(len(col.resting[(start.date(), "Watch")]), imports.MAX_A_DAY)
        self.assertEqual(len(col.hrv[("hrv_sdnn", start.date(), "Watch")]), imports.MAX_A_DAY)
        self.assertEqual(col.too_many, 15)
        stats = imports.Stats()
        imports.candidates(col, stats, {"kg": "kg", "bpm": "bpm", "ms": "ms"})
        self.assertEqual(stats.reasons.get(imports.TOO_MANY), 15)


class AppleTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def test_identical_weigh_ins_are_saved_once(self):
        path = make_zip([WEIGH_IN] * 20_000)
        out, code = run_import(self.home, path)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(entries(self.home, "weight")), 1, out)
        self.assertLess(os.path.getsize(os.path.join(self.home, "index.jsonl")), 10_000)

    def test_a_megabyte_with_no_tag_is_damaged(self):
        huge = WEIGH_IN.replace('sourceName="Scale"', 'sourceName="' + "S" * (3 * 1024 * 1024) + '"')
        out, code = run_import(self.home, make_zip([huge]))
        self.assertNotEqual(code, 0, out)
        self.assertIn("damaged", out["error"])
        self.assertEqual(entries(self.home, "weight"), [])

    def test_an_entity_declaration_refuses_the_export(self):
        xml = (
            HEAD + '<!DOCTYPE HealthData [<!ELEMENT HealthData ANY><!ENTITY big "' + "x" * 1000 + '">]>\n'
            '<HealthData locale="en_US">\n'
            ' <ExportDate value="2026-10-30 08:00:00 -0500"/>\n'
            f" {WEIGH_IN.replace('Scale', '&big;')}\n"
            "</HealthData>\n"
        )
        out, code = run_import(self.home, _apple(xml))
        self.assertNotEqual(code, 0, out)
        self.assertIn("damaged", out["error"])


if __name__ == "__main__":
    unittest.main()
