"""Apple Health import (§6.12, §13.1 zips): synthetic export.zip files built here."""

import json
import os
import tempfile
import unittest
import zipfile

import helpers
import scenarios
from vitruvian import store

HK = "HKQuantityTypeIdentifier"
EXPORT_DAY = "2026-10-30 08:00:00 -0500"


def rec(kind, value, start, end=None, unit="", source="Test iPhone"):
    end = end or start
    u = f' unit="{unit}"' if unit else ""
    return (
        f'<Record type="{kind}" sourceName="{source}" sourceVersion="17"{u} '
        f'creationDate="{start}" startDate="{start}" endDate="{end}" value="{value}"/>'
    )


def sleep(stage, start, end, source="Test Watch"):
    return (
        f'<Record type="HKCategoryTypeIdentifierSleepAnalysis" sourceName="{source}" '
        f'startDate="{start}" endDate="{end}" value="HKCategoryValueSleepAnalysis{stage}"/>'
    )


def make_zip(lines, extra_member=None):
    folder = tempfile.mkdtemp(prefix="zip-", dir=os.environ["VITRUVIAN_HOME"])
    path = os.path.join(folder, "export.zip")
    xml = "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            "<!DOCTYPE HealthData [<!ELEMENT HealthData ANY>]>",
            '<HealthData locale="en_US">',
            f' <ExportDate value="{EXPORT_DAY}"/>',
            ' <Me HKCharacteristicTypeIdentifierBiologicalSex="HKBiologicalSexMale"/>',
            *[" " + line for line in lines],
            "</HealthData>",
        ]
    )
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("apple_health_export/export.xml", xml)
        z.writestr("apple_health_export/export_cda.xml", "<ClinicalDocument/>")
        if extra_member:
            z.writestr(*extra_member)
    return path


def run_import(home, zpath):
    return helpers.run(home, "import-apple-health", zpath)


def entries(home, metric=None):
    got, _ = store.Store(home).read_index()
    return [e for e in got if metric is None or e["metric"] == metric]


class ImportTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def test_ios16_duplicate_start_date(self):
        bad = (
            f'<Record type="{HK}BodyMass" sourceName="Scale" unit="lb" '
            'startDate="2026-10-20 07:00:00 -0500" startDate="2026-10-20 07:00:00 -0500" '
            'endDate="2026-10-20 07:00:00 -0500" value="210.4"/>'
        )
        out, code = run_import(self.home, make_zip([bad]))
        self.assertEqual(code, 0, out)
        w = entries(self.home, "weight")
        self.assertEqual(len(w), 1)
        self.assertAlmostEqual(w[0]["value"], round(210.4 * 0.45359237, 4))
        self.assertEqual(w[0]["source"], "apple_health")
        self.assertEqual(w[0]["orig"], {"value": "210.4", "unit": "lb"})

    def test_no_body_fat_or_lean_mass_from_a_scale(self):
        """D141: the export's body fat and lean mass are skipped; its weight is not."""
        out, code = run_import(
            self.home,
            make_zip(
                [
                    rec(HK + "BodyFatPercentage", "0.185", "2026-10-20 07:00:00 -0500", unit="%", source="Scale"),
                    rec(HK + "BodyFatPercentage", "18.2", "2026-10-21 07:00:00 -0500", unit="%", source="Scale"),
                    rec(HK + "LeanBodyMass", "152", "2026-10-21 07:00:00 -0500", unit="lb", source="Scale"),
                    rec(HK + "BodyMass", "187", "2026-10-21 07:00:00 -0500", unit="lb", source="Scale"),
                ]
            ),
        )
        self.assertEqual((code, out["added"]), (0, 1), out)
        self.assertEqual(entries(self.home, "body_fat_pct"), [])
        self.assertEqual(entries(self.home, "lean_mass"), [])
        self.assertEqual(len(entries(self.home, "weight")), 1)

    def test_hrv_from_whoop_and_from_the_watch(self):
        """Round 25: Apple Health keeps HRV as SDNN whatever wrote it, so the WHOOP relabel went: all of it is SDNN.
        Round 29: a day an Apple Watch wrote keeps the watch's value, and another app's that day goes."""
        run_import(
            self.home,
            make_zip(
                [
                    rec(HK + "HeartRateVariabilitySDNN", "60", "2026-10-20 03:00:00 -0500", unit="ms", source="WHOOP"),
                    rec(HK + "HeartRateVariabilitySDNN", "70", "2026-10-20 04:00:00 -0500", unit="ms", source="WHOOP"),
                    rec(
                        HK + "HeartRateVariabilitySDNN",
                        "40",
                        "2026-10-20 05:00:00 -0500",
                        unit="ms",
                        source="Test’s Apple Watch",
                    ),
                ]
            ),
        )
        self.assertEqual(entries(self.home, "hrv_rmssd"), [])
        # the day takes one source (round 26), never both: the watch's (round 29)
        self.assertEqual(sorted(e["value"] for e in entries(self.home, "hrv_sdnn")), [40.0])

    def test_steps_keep_the_source_with_the_largest_total(self):
        run_import(
            self.home,
            make_zip(
                [
                    rec(HK + "StepCount", "3000", "2026-10-20 09:00:00 -0500", unit="count", source="Test iPhone"),
                    rec(HK + "StepCount", "2000", "2026-10-20 12:00:00 -0500", unit="count", source="Test iPhone"),
                    rec(HK + "StepCount", "6100", "2026-10-20 10:00:00 -0500", unit="count", source="Test Watch"),
                ]
            ),
        )
        steps = entries(self.home, "steps")
        self.assertEqual([(e["date"], e["value"]) for e in steps], [("2026-10-20", 6100.0)])

    def test_sleep_counts_stages_never_in_bed(self):
        night = [
            sleep("InBed", "2026-10-19 22:30:00 -0500", "2026-10-20 06:30:00 -0500"),
            sleep("AsleepCore", "2026-10-19 23:00:00 -0500", "2026-10-20 02:00:00 -0500"),
            sleep("AsleepDeep", "2026-10-20 02:00:00 -0500", "2026-10-20 03:00:00 -0500"),
            sleep("AsleepREM", "2026-10-20 03:00:00 -0500", "2026-10-20 04:30:00 -0500"),
            sleep("Awake", "2026-10-20 04:30:00 -0500", "2026-10-20 04:45:00 -0500"),
            sleep("AsleepCore", "2026-10-20 04:45:00 -0500", "2026-10-20 06:15:00 -0500"),
            sleep("AsleepCore", "2026-10-19 23:00:00 -0500", "2026-10-20 05:00:00 -0500", source="Other App"),
        ]
        run_import(self.home, make_zip(night))
        s = entries(self.home, "sleep_total")
        self.assertEqual([(e["date"], e["value"]) for e in s], [("2026-10-20", 420.0)])

    def test_a_night_with_no_stages_counts_in_bed(self):
        """D140: in bed counts only on a night with no asleep stage."""
        nights = [
            sleep("InBed", "2026-10-19 23:00:00 -0500", "2026-10-20 06:30:00 -0500"),
            sleep("Awake", "2026-10-20 03:00:00 -0500", "2026-10-20 03:10:00 -0500"),
            sleep("InBed", "2026-10-20 22:30:00 -0500", "2026-10-21 06:30:00 -0500"),
            sleep("AsleepCore", "2026-10-20 23:00:00 -0500", "2026-10-21 06:00:00 -0500"),
        ]
        run_import(self.home, make_zip(nights))
        s = entries(self.home, "sleep_total")
        self.assertEqual([(e["date"], e["value"]) for e in s], [("2026-10-20", 450.0), ("2026-10-21", 420.0)])

    def test_a_night_counts_on_its_wake_day_as_one_session(self):
        """D143: stages before midnight belong to the night that ends the next morning; an awake
        stretch of 2.5 hours keeps the night one session and is not sleep."""
        night = [
            sleep("AsleepCore", "2026-10-19 21:00:00 -0500", "2026-10-19 23:00:00 -0500"),
            sleep("Awake", "2026-10-19 23:00:00 -0500", "2026-10-20 01:30:00 -0500"),
            sleep("AsleepDeep", "2026-10-20 01:30:00 -0500", "2026-10-20 02:30:00 -0500"),
            sleep("AsleepCore", "2026-10-20 02:30:00 -0500", "2026-10-20 06:00:00 -0500"),
        ]
        run_import(self.home, make_zip(night))
        s = entries(self.home, "sleep_total")
        self.assertEqual([(e["date"], e["value"]) for e in s], [("2026-10-20", 390.0)])

    def test_a_night_ending_on_the_export_day_is_skipped_whole(self):
        night = [
            sleep("AsleepCore", "2026-10-29 22:00:00 -0500", "2026-10-29 23:30:00 -0500"),
            sleep("AsleepCore", "2026-10-29 23:30:00 -0500", "2026-10-30 06:00:00 -0500"),
        ]
        out, _ = run_import(self.home, make_zip(night))
        self.assertEqual(entries(self.home, "sleep_total"), [])
        self.assertEqual(out["reasons"].get("export day"), 1)

    def test_the_source_with_staged_nights_wins(self):
        """D142, per night since round 25: the watch's staged nights beat the phone's in-bed time, and the night the
        watch didn't record keeps the phone's."""
        phone = [
            sleep("InBed", f"2026-10-{n - 1} 22:00:00 -0500", f"2026-10-{n} 07:00:00 -0500", source="iPhone")
            for n in (18, 19, 20)
        ]
        watch = [
            sleep("AsleepCore", "2026-10-18 23:00:00 -0500", "2026-10-19 05:00:00 -0500"),
            sleep("AsleepCore", "2026-10-19 23:00:00 -0500", "2026-10-20 06:00:00 -0500"),
        ]
        run_import(self.home, make_zip(phone + watch))
        s = entries(self.home, "sleep_total")
        self.assertEqual(
            [(e["date"], e["value"], helpers.device(e["source_name"], "iPhone", "Test Watch")) for e in s],
            [("2026-10-18", 540.0, "iPhone"), ("2026-10-19", 360.0, "Test Watch"), ("2026-10-20", 420.0, "Test Watch")],
        )

    def test_correlation_blood_pressure_is_imported_once(self):
        t = "2026-10-20 07:00:00 -0500"
        corr = (
            '<Correlation type="HKCorrelationTypeIdentifierBloodPressure" sourceName="Cuff" '
            + f'startDate="{t}" endDate="{t}">'
            + rec(HK + "BloodPressureSystolic", "128", t, unit="mmHg", source="Cuff")
            + rec(HK + "BloodPressureDiastolic", "82", t, unit="mmHg", source="Cuff")
            + "</Correlation>"
        )
        top = [
            rec(HK + "BloodPressureSystolic", "128", t, unit="mmHg", source="Cuff"),
            rec(HK + "BloodPressureDiastolic", "82", t, unit="mmHg", source="Cuff"),
        ]
        run_import(self.home, make_zip([corr, *top]))
        self.assertEqual([e["value"] for e in entries(self.home, "bp_systolic")], [128.0])
        self.assertEqual([e["value"] for e in entries(self.home, "bp_diastolic")], [82.0])

    def test_the_export_day_is_skipped(self):
        out, _ = run_import(
            self.home,
            make_zip(
                [
                    rec(HK + "BodyMass", "95", "2026-10-29 07:00:00 -0500", unit="kg"),
                    rec(HK + "BodyMass", "94", "2026-10-30 07:00:00 -0500", unit="kg"),
                ]
            ),
        )
        self.assertEqual([e["value"] for e in entries(self.home, "weight")], [95.0])
        self.assertEqual(out["reasons"].get("export day"), 1)

    def test_reimport_is_idempotent_and_a_change_supersedes(self):
        first = [
            rec(HK + "BodyMass", "95", "2026-10-28 07:00:00 -0500", unit="kg"),
            rec(HK + "RestingHeartRate", "58", "2026-10-28 06:00:00 -0500", unit="count/min"),
        ]
        run_import(self.home, make_zip(first))
        out, _ = run_import(self.home, make_zip(first))
        self.assertEqual((out["added"], out["updated"], out["unchanged"]), (0, 0, 2))
        changed = [rec(HK + "BodyMass", "95.5", "2026-10-28 07:00:00 -0500", unit="kg"), first[1]]
        out, _ = run_import(self.home, make_zip(changed))
        self.assertEqual((out["added"], out["updated"]), (0, 1))
        card, _ = helpers.run(self.home, "--units", "metric", "card")
        self.assertEqual(card["body"]["weight"]["you"], "95.5 kg")
        self.assertEqual(len(entries(self.home, "weight")), 2)

    def test_height_latest_only_and_units(self):
        run_import(
            self.home,
            make_zip(
                [
                    rec(HK + "Height", "1.85", "2025-01-01 07:00:00 -0500", unit="m"),
                    rec(HK + "Height", "188", "2026-01-01 07:00:00 -0500", unit="cm"),
                    rec(HK + "VO2Max", "44.1", "2026-10-01 07:00:00 -0500", unit="mL/min·kg"),
                    rec(HK + "WaistCircumference", "36", "2026-10-02 07:00:00 -0500", unit="in"),
                ]
            ),
        )
        h = [e for e in entries(self.home, "height") if e["source"] == "apple_health"]
        self.assertEqual([e["value"] for e in h], [188.0])
        self.assertEqual([e["value"] for e in entries(self.home, "vo2max")], [44.1])
        self.assertEqual([e["value"] for e in entries(self.home, "waist")], [91.44])

    def test_status_and_the_health_view(self):
        out, _ = run_import(
            self.home, make_zip([rec(HK + "RestingHeartRate", "58", "2026-10-28 06:00:00 -0500", unit="count/min")])
        )
        with open(os.path.join(self.home, "status.json")) as f:
            status = json.load(f)
        # the finished status names its zip too, for the status line (round 26)
        done = {"state": "done", "message": "Imported 1 new value", "name": "export.zip"}
        self.assertEqual((status, out["added"]), (done, 1))
        card, _ = helpers.run(self.home, "card")
        self.assertNotIn("sources", card["health"])  # Records lists imports (D173)
        daily = card["health"]["daily"][0]
        self.assertEqual((daily["mean30"], daily["date"]), ("58 bpm", "Oct 28"))

    def test_not_an_export(self):
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        path = os.path.join(folder, "other.zip")
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("hello.txt", "hi")
        out, code = helpers.run(self.home, "import-apple-health", path)
        self.assertEqual(code, 1)
        # any other zip is opened safely, and its text goes to the agent, never to an importer (round 26)
        out, code = helpers.run(self.home, "add", path)
        self.assertEqual((code, out.get("kind")), (0, "add"), out)


class AddExportTest(unittest.TestCase):
    def test_add_routes_the_zip_to_the_importer(self):
        home = helpers.new_home()
        z = make_zip([rec(HK + "BodyMass", "95", "2026-10-28 07:00:00 -0500", unit="kg")])
        out, code = helpers.run(home, "add", z)
        self.assertEqual((code, out["kind"], out["launched"]), (0, "import", False))
        # the zip's path in the run's environment, never on its command line (round 37, R24-E8)
        self.assertEqual(out["command"][-2:], ["import-apple-health", "--args-env"])
        self.assertEqual(json.loads(out["environment"]["VITRUVIAN_ARGS"]), [z])
        self.assertIn("--data", out["command"])
        card, _ = helpers.run(home, "card")
        self.assertEqual(card["import"]["state"], "starting")


if __name__ == "__main__":
    unittest.main()
