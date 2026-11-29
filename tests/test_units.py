"""Units, conversions, number and date parsing (§5.2, §6.10, §6.13)."""

import datetime as dt
import json
import os
import unittest

import helpers  # noqa: F401  (guard + engine path)
from vitruvian import dictionary, parse, units

TODAY = dt.date(2026, 10, 30)
LATER = (TODAY + dt.timedelta(days=2)).isoformat()


class SystemTest(unittest.TestCase):
    def test_locale_territory(self):
        self.assertEqual(units.system({"LANG": "en_US.UTF-8"}), "us")
        self.assertEqual(units.system({"LANG": "en_GB.UTF-8"}), "metric")
        self.assertEqual(units.system({"LANG": "my_MM.UTF-8"}), "us")
        self.assertEqual(units.system({"LANG": "en_US.UTF-8", "LC_MEASUREMENT": "de_DE.UTF-8"}), "metric")
        self.assertEqual(units.system({"LC_ALL": "en_LR.UTF-8", "LANG": "de_DE"}), "us")
        self.assertEqual(units.system({}), "metric")

    def test_setting_overrides(self):
        self.assertEqual(units.system({"LANG": "en_US.UTF-8"}, "metric"), "metric")
        self.assertEqual(units.system({"LANG": "de_DE.UTF-8"}, "us"), "us")


class DictionaryTest(unittest.TestCase):
    def test_46_metrics_in_four_groups(self):
        """D163: 17 labs (Lp(a) has two ids, mass and molar), 18 lab ids."""
        groups = {g: dictionary.ids_in(g) for g in dictionary.GROUPS}
        self.assertEqual({g: len(v) for g, v in groups.items()}, {"body": 17, "fitness": 4, "daily": 7, "labs": 18})
        self.assertEqual(len({m["id"] for m in dictionary.metrics()}), 46)

    def test_every_tape_site_has_ratio_and_allowable(self):
        for sid in dictionary.TAPE_SITES:
            m = dictionary.get(sid)
            self.assertIn("ideal_ratio", m)
            self.assertIn("ansur_allowable_mm", m)

    def test_every_unit_round_trips(self):
        for m in dictionary.metrics():
            for unit in m["accept_units"]:
                with self.subTest(metric=m["id"], unit=unit):
                    there = units.to_canonical(m["id"], 10.0, unit)
                    self.assertAlmostEqual(units.from_canonical(m["id"], there, unit), 10.0)

    def test_display_units_are_accepted(self):
        for m in dictionary.metrics():
            for sysname in ("us", "metric"):
                unit = m["display"][sysname]["unit"]
                if unit in ("ft_in", "h_min", "count", "score"):
                    continue
                self.assertIsNotNone(units.accepted(m["id"], unit), (m["id"], unit))


class LabConversionTest(unittest.TestCase):
    """§5.2 lab table: conventional × factor = SI; the dictionary stores SI → conventional."""

    def test_factors(self):
        self.assertAlmostEqual(units.to_canonical("ldl_c", 2.586, "mmol/L"), 100.0)
        self.assertAlmostEqual(units.to_canonical("total_cholesterol", 5.2, "mmol/L"), 201.08, places=2)
        self.assertAlmostEqual(units.to_canonical("triglycerides", 1.129, "mmol/L"), 100.0)
        self.assertAlmostEqual(units.to_canonical("glucose_fasting", 5.551, "mmol/L"), 100.0)
        self.assertAlmostEqual(units.to_canonical("apob", 0.9, "g/L"), 90.0)
        self.assertAlmostEqual(units.to_canonical("lpa_mass", 0.3, "g/L"), 30.0)

    def test_hba1c_formula(self):
        self.assertAlmostEqual(units.to_canonical("hba1c", 48, "mmol/mol"), 0.09148 * 48 + 2.152)
        self.assertAlmostEqual(units.to_canonical("hba1c", 5.6, "%"), 5.6)

    def test_lpa_never_crosses(self):
        self.assertIsNone(units.accepted("lpa_mass", "nmol/L"))
        self.assertIsNone(units.accepted("lpa_molar", "mg/dL"))
        self.assertIsNone(units.accepted("lpa_molar", "g/L"))

    def test_unit_spelling(self):
        self.assertIsNotNone(units.accepted("ldl_c", "mg/dl"))
        self.assertIsNotNone(units.accepted("ldl_c", " MG/DL "))
        self.assertIsNone(units.accepted("ldl_c", None))
        self.assertIsNone(units.accepted("ldl_c", "mg"))


class ParseNumberTest(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(parse.number("104", "us"), (104.0, None))
        self.assertEqual(parse.number("5.2", "metric"), (5.2, None))
        self.assertEqual(parse.number(".5", "us"), (0.5, None))

    def test_qualifier_kept(self):
        self.assertEqual(parse.number("<0.5", "us"), (0.5, "<"))
        self.assertEqual(parse.number("> 300", "us"), (300.0, ">"))
        self.assertEqual(parse.number("≤5", "us"), (5.0, "<="))

    def test_comma_decimal_only_in_metric(self):
        self.assertEqual(parse.number("5,2", "metric"), (5.2, None))
        self.assertIsNone(parse.number("5,2", "us"))
        self.assertEqual(parse.number("12,500", "us"), (12500.0, None))

    def test_unparseable(self):
        for s in ("", "abc", "1.2.3", "positive", None, "1e5"):
            self.assertIsNone(parse.number(s, "us"), s)


class ParseDateTest(unittest.TestCase):
    def test_iso(self):
        self.assertEqual(parse.date("2026-10-14", "metric", TODAY), (dt.date(2026, 10, 14), None))
        self.assertEqual(parse.date("2026-10-14T08:00", "us", TODAY)[0], dt.date(2026, 10, 14))

    def test_us_is_month_first(self):
        self.assertEqual(parse.date("10/14/2026", "us", TODAY), (dt.date(2026, 10, 14), None))
        # round 25: a day valid both ways is never guessed from Units
        self.assertIsNone(parse.date("03/04/2026", "us", TODAY)[0])

    def test_metric_is_day_first(self):
        self.assertEqual(parse.date("14/10/2026", "metric", TODAY), (dt.date(2026, 10, 14), None))
        self.assertIsNone(parse.date("03/04/2026", "metric", TODAY)[0])

    def test_one_real_day_reads_as_it_in_either_units(self):
        """Round 50 (R49b-5): 14 is no month, so either way round the date is Oct 14, never held."""
        for system in ("us", "metric"):
            for text in ("10/14/2026", "14/10/2026"):
                self.assertEqual(parse.date(text, system, TODAY), (dt.date(2026, 10, 14), None), (text, system))

    def test_held(self):
        self.assertIn("read both ways", parse.date("03/04/2026", "us", TODAY)[1])
        self.assertIn("Two-digit year", parse.date("10/14/26", "us", TODAY)[1])
        self.assertIn("future", parse.date(LATER, "us", TODAY)[1])
        self.assertIn("Date unclear", parse.date("Oct 14", "us", TODAY)[1])
        self.assertEqual(parse.date(None, "us", TODAY)[1], "No date: add it with Fix.")


class FormatTest(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(units.num(12.85, 1), "12.9")
        self.assertEqual(units.num(8000, 0), "8,000")
        self.assertEqual(units.num(-0.01, 1), "0.0")

    def test_height(self):
        self.assertEqual(units.height_text(74 * 2.54, "us"), "6′2″")
        self.assertEqual(units.height_text(187.96, "metric"), "188 cm")

    def test_dates(self):
        self.assertEqual(units.date_text("2026-10-14", "us", TODAY), "Oct 14")
        self.assertEqual(units.date_text("2025-10-14", "us", TODAY), "Oct 14, 2025")
        self.assertEqual(units.date_text("2026-10-14", "metric", TODAY), "Oct 14")

    def test_sleep(self):
        self.assertEqual(units.hours_minutes(445), "7 h 25 min")


class ThemeTest(unittest.TestCase):
    def test_yellow_from_the_theme_meets_3_to_1(self):
        from vitruvian import theme

        for name, bg in (("theme-dark", "#1a1b26"), ("theme-light", "#f5f5f0")):
            t = theme.attention({"VITRUVIAN_THEME_DIR": os.path.join(helpers.FIXTURES, name)})
            self.assertGreaterEqual(theme.contrast(t["attention"], bg), 3.0, name)

    def test_light_yellow_had_to_move(self):
        """Positive control: the light fixture's #f0d000 fails 3:1 as given."""
        from vitruvian import theme

        self.assertLess(theme.contrast("#f0d000", "#f5f5f0"), 3.0)

    def test_missing_theme_falls_back(self):
        from vitruvian import theme

        t = theme.attention({"VITRUVIAN_THEME_DIR": "/nonexistent"})
        self.assertTrue(t["attention"].startswith("#"))


class DictionaryFileTest(unittest.TestCase):
    def test_is_valid_json_with_a_version(self):
        with open(os.path.join(helpers.ENGINE_ROOT, "data", "dictionary.json"), encoding="utf-8") as f:
            doc = json.load(f)
        self.assertEqual(doc["format"], 2)
        self.assertTrue(doc["version"])


class IdealBySexTest(unittest.TestCase):
    """D88: the anchor and every ideal ratio and fitness ideal are keyed by sex; only "male" is filled in."""

    def test_only_male_is_filled_in(self):
        from vitruvian import ideal

        self.assertEqual(set(ideal.ANCHORS), {"male"})
        for m in dictionary.metrics():
            for key in ("ideal_ratio", "ideal"):
                if key in m:
                    self.assertEqual(set(m[key]), {"male"}, (m["id"], key))

    def test_positive_control_another_sex_is_data_only(self):
        from vitruvian import ideal

        keyed = [(m, k) for m in dictionary.metrics() for k in ("ideal_ratio", "ideal") if k in m]
        ideal.ANCHORS["test"] = {"ref_height_m": 1.65, "body_fat_pct": 22.0, "ffmi_at_ref": 17.0}
        for m, k in keyed:
            m[k]["test"] = m[k]["male"] * 0.9
        try:
            other, male = ideal.ideal(170.0, "test"), ideal.ideal(170.0)
            self.assertEqual(other["body_fat_pct"], 22.0)
            self.assertAlmostEqual(other["sites"]["waist"], male["sites"]["waist"] * 0.9)
            self.assertLess(other["lean_kg"], male["lean_kg"])
        finally:
            del ideal.ANCHORS["test"]
            for m, k in keyed:
                del m[k]["test"]
        self.assertEqual(set(ideal.ANCHORS), {"male"})


if __name__ == "__main__":
    unittest.main()
