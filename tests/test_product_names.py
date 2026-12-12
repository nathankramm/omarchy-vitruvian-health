"""D515: Records names every file of a WHOOP, Health Connect or Apple Health export by its product. A WHOOP
sleeps.csv added as a document read "Data file" (round 65's live pictures), so a product's own file names name it
too, not only its column names. Another app's data file is still a "Data file"."""

import json
import os
import unittest

import helpers
import scenarios
from scenarios import d
from test_records_changelog import card_of, groups, lab, texts


def doc(name, ago, sha, metric="resting_hr", label="Resting HR", unit="bpm"):
    e = lab(metric, 55, ago, "P" + sha, sha=sha * 64, name=name, unit=unit)
    e["orig"]["label"] = label
    return e


def kinds(entries):
    _, card = card_of(entries)
    return [line.split(" · ")[1] for line in texts(groups(card)["other"])]


class ProductNamesTest(unittest.TestCase):
    def test_every_file_of_whoops_export_is_a_whoop_export(self):
        names = ("sleeps.csv", "workouts.csv", "journal_entries.csv", "physiological_cycles.csv")
        rows = [doc(name, 1 + i, "1234"[i], label="Total sleep") for i, name in enumerate(names)]
        self.assertEqual(kinds(rows), ["WHOOP export"] * 4)

    def test_a_sleeps_csv_whose_values_were_named_another_way_is_still_whoops(self):
        # the live record's sleeps.csv: the agent named its values in its own words, not WHOOP's columns
        row = doc("sleeps.csv", 3, "5", metric="sleep_total", label="Sleep duration", unit="min")
        self.assertEqual(kinds([row]), ["WHOOP export"])

    def test_health_connects_files_are_a_health_connect_export(self):
        rows = [
            doc("Health Connect.zip", 1, "6"),
            doc("health_connect_export.db", 2, "7"),
            doc("HealthConnect.zip", 3, "f"),
        ]
        self.assertEqual(kinds(rows), ["Health Connect export"] * 3)

    def test_apple_healths_files_are_an_apple_health_export(self):
        names = ("export.xml", "export_cda.xml", "apple_health_export.zip", "Apple Health 2026.zip")
        rows = [doc(name, 1 + i, "89a0"[i]) for i, name in enumerate(names)]
        self.assertEqual(kinds(rows), ["Apple Health export"] * 4)

    def test_another_apps_data_file_is_still_a_data_file(self):
        rows = [doc("garmin-daily.json", 1, "b"), doc("readings.TSV", 2, "c"), doc("fitbit.csv", 3, "d")]
        self.assertEqual(kinds(rows), ["Data file"] * 3)

    def test_a_pdf_is_never_named_by_a_word_inside_another_word(self):
        # "export.xml" names Apple's file, not every file whose name holds "export"
        self.assertEqual(kinds([doc("export-results.pdf", 1, "e", metric="bp_systolic", unit="mmHg")]), ["Visit note"])


class BannerTest(unittest.TestCase):
    def test_the_banner_keeps_each_products_name_as_it_is_written(self):
        rows = [doc("Health Connect.zip", 1, "6"), doc("export.xml", 2, "8"), doc("sleeps.csv", 3, "5")]
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only() + rows)
        for pid, said in (
            ("P6", "Added 1 value from your Oct 29 Health Connect export"),
            ("P8", "Added 1 value from your Oct 28 Apple Health export"),
            ("P5", "Added 1 value from your Oct 27 WHOOP export"),
        ):
            with open(os.path.join(home, "intake.json"), "w", encoding="utf-8") as f:
                json.dump({"proposal": pid, "at": f"{d(0)}T09:00:00-05:00"}, f)
            card, _ = helpers.run(home, "card")
            self.assertEqual(card["intake"]["text"], said)


if __name__ == "__main__":
    unittest.main()
