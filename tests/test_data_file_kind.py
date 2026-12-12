"""A data file is never a visit note (round 63, item 46): a wearable's CSV added as a document read "Visit note · 132
values" in Records and "Added 132 values from your Nov 11 visit note" in the banner. It is named by its product when
Vitruvian knows it (WHOOP's own file names and columns), else "Data file", read at display time from what each value
already keeps, so an older record needs no change."""

import datetime as dt
import json
import os
import unittest

import helpers
import scenarios
from scenarios import d
from test_records_changelog import card_of, groups, lab, texts


def daily(metric, value, ago, pid, name, label, unit="bpm"):
    return lab(metric, value, ago, pid, sha=pid[-1] * 64, name=name, unit=unit)


def labeled(e, label):
    e["orig"]["label"] = label
    return e


NOW = dt.datetime(2026, 10, 30, 9, 0, tzinfo=dt.timezone(dt.timedelta(hours=-5)))


class DataFileKindTest(unittest.TestCase):
    def test_a_whoop_csv_is_a_whoop_export(self):
        _, card = card_of(
            [
                labeled(daily("resting_hr", 52 + i, 10 + i, "P1", "physiological_cycles.csv", ""), "RHR")
                for i in range(3)
            ]
        )
        self.assertEqual(texts(groups(card)["other"]), ["Oct 20 · WHOOP export · 3 values"])

    def test_sleeps_csv_with_whoops_own_column_is_a_whoop_export(self):
        e = labeled(daily("sleep_total", 410, 6, "P2", "sleeps.csv", "", unit="min"), "Asleep duration (min)")
        _, card = card_of([e])
        self.assertEqual(texts(groups(card)["other"]), ["Oct 24 · WHOOP export · 1 value"])

    def test_another_apps_csv_is_a_data_file(self):
        # D515: sleeps.csv and export.xml are WHOOP's and Apple Health's own names (tests/test_product_names.py)
        rows = [
            labeled(daily("sleep_total", 400, 4, "P3", "sleep-log.csv", "", unit="min"), "Total sleep"),
            labeled(daily("resting_hr", 55, 5, "P4", "garmin-daily.json", ""), "Resting HR"),
            labeled(daily("steps", 9000, 7, "P5", "steps.xml", "", unit="count"), "Steps"),
            labeled(daily("resting_hr", 58, 8, "P6", "readings.TSV", ""), "Pulse"),
        ]
        _, card = card_of(rows)
        self.assertEqual(
            texts(groups(card)["other"]),
            [
                "Oct 26 · Data file · 1 value",
                "Oct 25 · Data file · 1 value",
                "Oct 23 · Data file · 1 value",
                "Oct 22 · Data file · 1 value",
            ],
        )

    def test_a_zip_of_data_files_says_so_and_a_whoop_named_zip_is_whoops(self):
        flagged = lab("resting_hr", 54, 3, "P7", sha="7" * 64, name="export.zip", unit="bpm")
        flagged["doc"]["data"] = True
        whoop_zip = lab("hrv_rmssd", 61, 9, "P8", sha="8" * 64, name="my_whoop_data_2026_11_11.zip", unit="ms")
        _, card = card_of([flagged, whoop_zip])
        self.assertEqual(
            texts(groups(card)["other"]), ["Oct 27 · Data file · 1 value", "Oct 21 · WHOOP export · 1 value"]
        )

    def test_a_visit_note_scan_and_a_pdf_with_whoops_column_names_keep_their_kind(self):
        rows = [
            lab("bp_systolic", 122, 12, "P9", sha="9" * 64, name="visit.pdf", unit="mmHg"),
            labeled(
                lab("resting_hr", 60, 13, "PA", sha="a" * 64, name="clinic.pdf", unit="bpm"), "Resting heart rate (bpm)"
            ),
            lab("body_fat_pct", 19.0, 14, "PB", sha="b" * 64, name="inbody.csv", unit="%"),
        ]
        _, card = card_of(rows)
        self.assertEqual(
            texts(groups(card)["other"]),
            ["Oct 18 · Visit note · 1 value", "Oct 17 · Visit note · 1 value", "Oct 16 · Body scan · 1 value"],
        )

    def test_the_banner_names_the_data_file(self):
        rows = [
            labeled(daily("resting_hr", 52 + i, 1 + i, "PC", "physiological_cycles.csv", ""), "RHR") for i in range(2)
        ]
        rows += [labeled(daily("resting_hr", 60, 2, "PD", "fitbit.csv", ""), "Resting heart rate")]
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only() + rows)
        for pid, said in (
            ("PC", "Added 2 values from your Oct 29 WHOOP export"),
            ("PD", "Added 1 value from your Oct 28 data file"),
        ):
            with open(os.path.join(home, "intake.json"), "w", encoding="utf-8") as f:
                json.dump({"proposal": pid, "at": f"{d(0)}T09:00:00-05:00"}, f)
            card, _ = helpers.run(home, "card")
            self.assertEqual(card["intake"]["text"], said)


class EntryKeepsDataTest(unittest.TestCase):
    """A value saved from a zip of data files keeps that it came from one, so Records can say it later."""

    def test_the_saved_doc_carries_data_only_for_a_zip_of_data(self):
        from vitruvian import proposal

        row = {"row": 1, "date": d(1), "label": "RHR", "metric": "resting_hr", "value": 55.0, "qualifier": None}
        row.update({"lab_range": None, "value_as_written": "55", "unit_as_written": "bpm", "fixed": False})
        row.update({"fasting_as_written": None, "status": "ok"})
        base = {"request_id": "R1", "document": {"sha256": "c" * 64, "name": "export.zip", "typed": False}}
        cases = [
            ({**base, "data": True, "files": ["a.csv", "b.json"]}, True),
            ({**base, "data": True, "files": ["a.csv", "visit.pdf"]}, False),
            (base, False),
        ]
        for request, data in cases:
            (entry,), _ = proposal.entries([row], [1], request, NOW, "auto")
            self.assertEqual(entry["doc"].get("data", False), data, request)


if __name__ == "__main__":
    unittest.main()
