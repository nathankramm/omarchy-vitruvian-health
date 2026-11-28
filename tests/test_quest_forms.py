"""Quest's own forms are read as written (round 35, G-5). The skill tells the agent to copy units exactly, and Quest
prints "mg/dL (calc)" for LDL-C and non-HDL-C and "% of total Hgb" for HbA1c, so those rows were held as "is not a
unit for"; and its "> OR = 40" for HDL-C and "> OR = 60" for eGFR were stored as no range at all. Every row is
synthetic."""

import unittest

from test_lab_fallback import lab
from test_lab_range_data import person, propose, saved
from vitruvian import brief, units


class UnitTest(unittest.TestCase):
    def test_calc_is_how_not_what(self):
        for mid, unit in (("ldl_c", "mg/dL (calc)"), ("non_hdl_c", "mg/dL (calc)"), ("ldl_c", "mmol/L (calculated)")):
            with self.subTest(mid=mid, unit=unit):
                self.assertIsNotNone(units.accepted(mid, unit))
        self.assertAlmostEqual(units.to_canonical("ldl_c", 112.0, "mg/dL (calc)"), 112.0)

    def test_percent_of_total_hemoglobin_is_the_percent(self):
        self.assertAlmostEqual(units.to_canonical("hba1c", 6.1, "% of total Hgb"), 6.1)
        self.assertEqual(units.with_unit("6.1", "% of total Hgb"), "6.1%")

    def test_a_calc_mark_never_makes_a_unit(self):
        self.assertIsNone(units.accepted("ldl_c", "(calc)"))
        self.assertIsNone(units.accepted("ldl_c", "g/L (calc)"))


class OrEqualTest(unittest.TestCase):
    def test_kept_and_read(self):
        self.assertEqual(units.lab_range("hdl_c", "> OR = 40"), "≥ 40")
        self.assertEqual(units.lab_range("egfr", "> OR = 60"), "≥ 60")
        self.assertEqual(units.lab_range("tsh", "< OR = 4.5 mIU/L"), "≤ 4.5 mIU/L")
        e = lab("hemoglobin", 12.6, "g/dL", lab_range=units.lab_range("hemoglobin", "> OR = 13.2"))
        self.assertEqual((brief.range_status(e), brief.range_source(e)), ("under", "lab"))


class SavedTest(unittest.TestCase):
    """Each row as an agent following the skill writes it saves, with its range."""

    def test_each_saves(self):
        for label, value, unit, metric, rng, kept in (
            ("HDL CHOLESTEROL", "52", "mg/dL", "hdl_c", "> OR = 40", "≥ 40"),
            ("LDL-CHOLESTEROL", "112", "mg/dL (calc)", "ldl_c", "<100", "<100"),
            ("HEMOGLOBIN A1c", "5.4", "% of total Hgb", "hba1c", "<5.7", "<5.7"),
        ):
            with self.subTest(metric=metric):
                home = person()
                out, code = propose(home, rng, label=label, value=value, unit=unit, metric=metric)
                self.assertEqual((code, out["saved"], out["waiting"]), (0, 1, 0), out)
                self.assertEqual(saved(home, metric)[0]["lab_range"], kept)


if __name__ == "__main__":
    unittest.main()
