"""The engine against the CSV (§6.1 check) and against the oracle on every scenario."""

import csv
import os
import unittest

import helpers
import oracle_vitruvian as oracle
import scenarios

CSV = os.path.join(helpers.FIXTURES, "perfect-man-by-height.csv")


class IdealCsvTest(unittest.TestCase):
    """For every whole inch 58–86 the engine must match the CSV in every column.
    A disagreement is a STOP: never change a ratio or formula to fit (§6.1)."""

    def rows(self):
        with open(CSV, encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def test_csv_covers_58_to_86(self):
        self.assertEqual([int(r["height_in"]) for r in self.rows()], list(range(58, 87)))

    def test_engine_matches_csv(self):
        from vitruvian import ideal

        for row in self.rows():
            hin = int(row["height_in"])
            i = ideal.ideal(hin * 2.54)
            got = {
                "weight_lb": i["weight_kg"] / oracle.LB,
                "lean_lb": i["lean_kg"] / oracle.LB,
                "body_fat_pct": i["body_fat_pct"],
                "ffmi": i["ffmi"],
                "bmi": i["bmi"],
                "waist_in": i["sites"]["waist"] / 2.54,
            }
            for site in oracle.RATIO:
                got[site + "_in"] = i["sites"][site] / 2.54
            for col, value in row.items():
                if col == "height_in":
                    continue
                with self.subTest(height_in=hin, column=col):
                    self.assertEqual(round(got[col], 1), float(value))

    def test_oracle_matches_csv(self):
        for row in self.rows():
            want = oracle.csv_row(int(row["height_in"]))
            for col, value in want.items():
                self.assertEqual(value, float(row[col]), (row["height_in"], col))

    def test_ffmi_passes_25_from_6_9(self):
        from vitruvian import ideal

        self.assertFalse(ideal.ffmi_above_line(80 * 2.54))
        self.assertTrue(ideal.ffmi_above_line(81 * 2.54))


class LabOracleTest(unittest.TestCase):
    """Every lab unit the dictionary accepts converts as the blueprint's table says."""

    def test_every_lab_unit(self):
        from vitruvian import dictionary, units

        for mid in dictionary.ids_in("labs"):
            for unit in dictionary.get(mid)["accept_units"]:
                with self.subTest(metric=mid, unit=unit):
                    self.assertAlmostEqual(units.to_canonical(mid, 5.0, unit), oracle.lab_canonical(mid, 5.0, unit))

    def test_cross_units_are_refused_by_both(self):
        from vitruvian import units

        for mid, unit in (("lpa_mass", "nmol/L"), ("lpa_molar", "mg/dL"), ("ldl_c", "g/L")):
            self.assertIsNone(units.accepted(mid, unit))
            with self.assertRaises(ValueError):
                oracle.lab_canonical(mid, 5.0, unit)


class UnitFactorOracleTest(unittest.TestCase):
    """Every length and mass unit of every body metric, against the oracle's constants."""

    def test_factors(self):
        from vitruvian import dictionary

        want = {"cm": {"cm": 1, "mm": 0.1, "m": 100, "in": oracle.INCH, "inch": oracle.INCH, "inches": oracle.INCH}}
        want["kg"] = {"kg": 1, "lb": oracle.LB, "lbs": oracle.LB, "pound": oracle.LB, "pounds": oracle.LB}
        for m in dictionary.metrics():
            if m["canonical_unit"] not in want:
                continue
            with self.subTest(metric=m["id"]):
                self.assertEqual(m["accept_units"], want[m["canonical_unit"]])


class ScenarioOracleTest(unittest.TestCase):
    def test_every_scenario(self):
        for name, make in scenarios.ALL.items():
            with self.subTest(scenario=name):
                home = helpers.new_home()
                entries = make()
                if entries:
                    helpers.write_index(home, entries)
                card, code = helpers.run(home, "card")
                self.assertEqual(code, 0)
                want = oracle.expected(home, scenarios.TODAY)
                got = card["numbers"]
                for key in want:
                    self.assertTrue(
                        oracle.close(got.get(key), want[key]), f"{name}.{key}: {got.get(key)!r} != {want[key]!r}"
                    )

    def test_the_threshold_scenarios_land_where_the_blueprint_says(self):
        """Positive controls: each targeted scenario reaches its intended branch."""
        want = {
            "dexa_28": ("measured", None),
            "dexa_29": ("estimate", None),
            "bf_15_cut": (None, "cut"),
            "bf_14_maintain": (None, "maintain"),
            "bf_12_build_lean_rich": (None, "build"),
            "bf_13_maintain_lean_rich": (None, "maintain"),
            "lean_97_5_build": (None, "build"),
            "lean_98_5_maintain": (None, "maintain"),
        }
        for name, (kind, phase) in want.items():
            with self.subTest(scenario=name):
                home = helpers.new_home()
                helpers.write_index(home, scenarios.ALL[name]())
                n = helpers.run(home, "card")[0]["numbers"]
                if kind:
                    self.assertEqual(n["body_fat_kind"], kind)
                if phase:
                    self.assertEqual(n["phase"], phase)

    def test_mockup_gaps(self):
        """§6.3 check against the mockup: 12.8 lb and 5.1 lb."""
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        card, _ = helpers.run(home, "card")
        self.assertEqual([h["value"] for h in card["body"]["headline"]], ["12.8 lb", "5.1 lb"])
        self.assertEqual(card["quick"]["status"], "Waist: 3.1 in to your ideal")


if __name__ == "__main__":
    unittest.main()
