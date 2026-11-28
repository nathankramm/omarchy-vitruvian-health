"""Round 44, F6: Add saved at once, as approved_via "auto", rows whose own label names another metric ("HDL
CHOLESTEROL" sent as LDL-C, "Hip circumference" as the waist, "Diastolic" as systolic) or a goal ("Goal weight" as a
weight), and the banner said "Added 5 values"; the record keeps no label, so the mix-up couldn't be seen later. A
label that names another of the dictionary's metrics, a test no metric is, or a goal, a ratio or another measure
sends its row to Review now. Every record is synthetic."""

import json
import os
import unittest

import helpers
from test_add import check, row, start_add, write_proposal
from vitruvian import proposal

WRONG = [
    row(1, "ldl_c", "HDL CHOLESTEROL", "52", "mg/dL", rng=">39"),
    row(2, "hdl_c", "LDL-CHOLESTEROL", "104", "mg/dL", rng="< 100"),
    row(3, "waist", "Hip circumference", "104", "cm"),
    row(4, "bp_systolic", "Diastolic", "82", "mmHg"),
    row(5, "weight", "Goal weight", "70", "kg"),
    row(6, "testosterone_total", "TESTOSTERONE, FREE", "9.1", "ng/dL"),
    row(7, "waist", "Hips", "104", "cm"),
    row(8, "weight", "Target weight", "70", "kg"),
]
RIGHT = [
    row(1, "ldl_c", "LDL-CHOLESTEROL", "104", "mg/dL", rng="< 100"),
    row(2, "hdl_c", "HDL CHOLESTEROL", "52", "mg/dL", rng=">39"),
    row(3, "total_cholesterol", "Cholesterol, Total", "182", "mg/dL"),
    row(4, "hba1c", "Hemoglobin A1c", "5.2", "%"),
]
# (label, metric) a lab or a scan writes rightly, then ones it can't be
SAME = [
    ("LDL Chol Calc (NIH)", "ldl_c"), ("Cholesterol, HDL", "hdl_c"), ("Non-HDL Cholesterol", "non_hdl_c"),
    ("eGFR (creatinine)", "egfr"), ("ALT (SGPT)", "alt"), ("Glucose, Fasting", "glucose_fasting"),
    ("Lipoprotein (a)", "lpa_molar"), ("Vitamin D, 25-Hydroxy", "vitamin_d_25oh"), ("Testosterone, Total, MS",
    "testosterone_total"), ("Total Body Fat %", "body_fat_pct"), ("Fat-free mass", "lean_mass"), ("Weight (kg)",
    "weight"), ("Heart rate variability", "hrv_rmssd"), ("VO2 max", "vo2max"), ("Result", "weight"),
]  # fmt: skip
OTHER = [
    ("Cholesterol, HDL", "total_cholesterol"), ("Non-HDL Cholesterol", "hdl_c"), ("Hemoglobin A1c", "hemoglobin"),
    ("Creatinine", "egfr"), ("AST (SGOT)", "alt"), ("Glucose", "hba1c"), ("Free T4", "tsh"), ("Iron", "ferritin"),
    ("Lean Mass", "weight"), ("Max heart rate", "resting_hr"), ("LDL/HDL Ratio", "ldl_c"), ("Hematocrit", "hemoglobin"),
]  # fmt: skip


def checked(rows):
    home, rid = start_add()
    write_proposal(home, rid, rows)
    out, code = check(home)
    assert code == 0, out
    return home, out


def saved(home):
    with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
        return [e for e in map(json.loads, f) if e.get("source") == "document"]


class ALabelNamingAnotherMetricWaitsTest(unittest.TestCase):
    def test_each_row_whose_label_says_another_value_waits_for_review(self):
        home, out = checked(WRONG)
        self.assertEqual([r["status"] for r in out["rows"]], ["check"] * len(WRONG), out["rows"])
        self.assertEqual(saved(home), [])
        for r in out["rows"]:
            self.assertTrue(r["reason"].endswith(proposal.READ_RIGHT), r)
            # Vitruvian's own names, never the document's words
            self.assertNotIn(r["label"], r["reason"])

    def test_labels_that_match_save_on_their_own(self):
        home, out = checked(RIGHT)
        self.assertEqual([r["status"] for r in out["rows"]], ["ok"] * len(RIGHT), out["rows"])
        self.assertEqual(len(saved(home)), len(RIGHT))

    def test_a_label_a_lab_writes_rightly_is_no_contradiction(self):
        from vitruvian import label_names

        for label, metric in SAME:
            with self.subTest(label=label):
                self.assertEqual(label_names.contradiction(label, metric), "")

    def test_a_label_for_another_test_or_measure_is_one(self):
        from vitruvian import label_names

        for label, metric in OTHER:
            with self.subTest(label=label):
                self.assertTrue(label_names.contradiction(label, metric))

    def test_the_persons_fix_is_theirs(self):
        home, rid = start_add()
        write_proposal(home, rid, [row(1, "waist", "Hip circumference", "104", "cm")])
        out, code = check(home)
        self.assertEqual((code, out["rows"][0]["status"]), (0, "check"), out)
        out, _ = helpers.run(home, "fix-row", rid, "1", "104", "cm", "--metric", "hips")
        self.assertEqual(out["row"]["status"], "ok", out)


if __name__ == "__main__":
    unittest.main()
