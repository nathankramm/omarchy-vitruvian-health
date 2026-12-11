"""D169: the change check, a reading check on values the agent read (documents and typed notes),
never a health judgment: a change at or past the metric's fold limit, on the converted values,
holds the row for one tap; a unit change alone does not (D170). Fold limits checked against the evidence's own table."""

import json
import os
import re
import unittest

import helpers
import scenarios
from test_add import check, row, start_add, write_proposal
from vitruvian import verbs_add

# the Change Check Evidence of 2026-11-02, "Hold if fold ≥ U", copied here by hand
EVIDENCE_FOLDS = {
    "total_cholesterol": 2.0,
    "ldl_c": 3.5,
    "hdl_c": 2.0,
    "triglycerides": 3.0,
    "apob": 3.0,
    "lpa_mass": 1.6,
    "lpa_molar": 1.6,
    "glucose_fasting": 2.5,
    "hba1c": 1.5,
    "alt": 5.0,
    "egfr": 1.5,
    "hs_crp": 8.0,
    "testosterone_total": 4.0,
    "hemoglobin": 1.4,
    "ferritin": 2.0,
    "vitamin_d_25oh": 2.0,
    "weight": 1.2,
    "waist": 1.2,
}
EVIDENCE_PMIDS = {
    "ldl_c": {"29941472", "35977427"},
    "alt": {"28428356", "37525518"},
    "egfr": {"28720681", "36275823", "34554658", "31171528", "34506692", "22762315"},
    "waist": {"18160939", "22626254", "25274418", "32020062"},
}
JUDGMENT = re.compile(r"\b(abnormal|high|low|worse|disease|diabetes|anemia|infection)\b", re.IGNORECASE)


def stored(metric, value, date, unit, written_unit=None, written=None, **more):
    return helpers.entry(
        metric,
        value,
        date,
        "document",
        unit=unit,
        doc={"sha256": "o" * 64, "name": "old.pdf"},
        proposal="POLD",
        orig={"value": written or f"{value:g}", "unit": written_unit or unit, "label": metric},
        **more,
    )


def verdicts(prior, rows):
    """proposal-check's rows for `rows` against a record holding `prior`, each change's reason as Review shows the
    person: the agent reads it without the earlier value (round 28, review E4; tests/test_agent_sees_less.py)."""
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only() + prior)
    home, rid = start_add(home)
    write_proposal(home, rid, rows)
    out, code = check(home)
    assert code == 0, out
    got = {r["row"]: r for r in out["rows"]}
    if any(r["reason"] == verbs_add.CHANGED_FOR_AGENT for r in got.values()):
        shown = {r["row"]: r["status_text"] for r in helpers.run(home, "card")[0]["held"]["rows"]}
        got = {
            n: {**r, "reason": shown[n]} if r["reason"] == verbs_add.CHANGED_FOR_AGENT else r for n, r in got.items()
        }
    return home, rid, got


LDL = [stored("ldl_c", 112, "2026-10-17", "mg/dL")]


class UnitTest(unittest.TestCase):
    """D170: a unit change alone holds nothing; the fold compares the converted values."""

    def test_a_pure_unit_change_passes(self):
        # the live check of 2026-11-03: 2.9 mmol/L is about 112 mg/dL
        _, _, rows = verdicts(LDL, [row(1, "ldl_c", "LDL-C", "2.9", "mmol/L")])
        self.assertEqual((rows[1]["status"], rows[1]["reason"]), ("ok", ""))
        weight = [helpers.entry("weight", 90.0, "2026-10-20", "checkin", orig={"value": "198.4", "unit": "lb"})]
        _, _, rows = verdicts(weight, [row(1, "weight", "Weight", "91", "kg")])
        self.assertEqual(rows[1]["status"], "ok")
        sleep = [helpers.entry("sleep_total", 420, "2026-10-20", "apple_health", unit="min", key="s|1")]
        _, _, rows = verdicts(sleep, [row(1, "sleep_total", "slept", "7", "h", date="2026-10-29")])
        self.assertEqual(rows[1]["status"], "ok")

    def test_a_value_read_under_the_wrong_unit_still_trips_the_fold(self):
        vit_d = [stored("vitamin_d_25oh", 38, "2026-10-17", "ng/mL")]
        _, _, rows = verdicts(vit_d, [row(1, "vitamin_d_25oh", "VITAMIN D", "38", "nmol/L")])
        self.assertEqual(
            (rows[1]["status"], rows[1]["reason"]),
            ("check", "Vitamin D (25-OH) 94.85 → 38 nmol/L since Oct 17: check it was read right."),
        )

    def test_the_same_unit_spelled_otherwise_passes(self):
        alt = [stored("alt", 22, "2026-10-17", "U/L", written_unit="IU/L")]
        _, _, rows = verdicts(alt, [row(1, "alt", "ALT", "25", "U/L")])
        self.assertEqual(rows[1]["status"], "ok")
        hr = [
            helpers.entry(
                "resting_hr", 58, "2026-10-20", "apple_health", unit="bpm", orig={"value": "58", "unit": "count/min"}
            )
        ]
        _, _, rows = verdicts(hr, [row(1, "resting_hr", "Pulse", "60", "bpm")])
        self.assertEqual(rows[1]["status"], "ok")

    def test_a_metric_without_a_fold_limit_is_never_held(self):
        tsh = [stored("tsh", 1.9, "2026-10-17", "mIU/L", written_unit="uIU/mL")]
        _, _, rows = verdicts(tsh, [row(1, "tsh", "TSH", "19", "uIU/mL")])
        self.assertEqual(rows[1]["status"], "ok")
        apob = [stored("apob", 86, "2026-10-17", "mg/dL")]
        _, _, rows = verdicts(apob, [row(1, "apob", "APOB", "0.9", "g/L")])
        self.assertEqual(rows[1]["status"], "ok")
        nonhdl = [stored("non_hdl_c", 137, "2026-10-17", "mg/dL")]
        _, _, rows = verdicts(nonhdl, [row(1, "non_hdl_c", "NON-HDL", "400", "mg/dL")])
        self.assertEqual(rows[1]["status"], "ok")


class FoldTest(unittest.TestCase):
    def status(self, value):
        _, _, rows = verdicts(LDL, [row(1, "ldl_c", "LDL-C", value, "mg/dL")])
        return rows[1]["status"], rows[1]["reason"]

    def test_at_the_limit_holds_and_under_it_passes(self):
        self.assertEqual(self.status("392"), ("check", "LDL-C 112 → 392 mg/dL since Oct 17: check it was read right."))
        self.assertEqual(self.status("391"), ("ok", ""))

    def test_alt_at_five_fold(self):
        alt = [stored("alt", 22, "2026-10-17", "U/L")]
        for value, want in (("110", "check"), ("109", "ok"), ("4.4", "check"), ("4.5", "ok")):
            _, _, rows = verdicts(alt, [row(1, "alt", "ALT", value, "U/L")])
            self.assertEqual(rows[1]["status"], want, value)

    def test_at_the_inverse_holds_and_over_it_passes(self):
        self.assertEqual(self.status("32"), ("check", "LDL-C 112 → 32 mg/dL since Oct 17: check it was read right."))
        self.assertEqual(self.status("33"), ("ok", ""))

    def test_the_review_compares_with_what_was_stored_before_this_document(self):
        old = [stored("ldl_c", 100, "2026-10-01", "mg/dL")]
        rows = [
            row(1, "ldl_c", "LDL-C", "112", "mg/dL", date="10/10/2026"),
            # 10/13, never 10/12: a day valid both ways waits for its own look (round 25)
            row(2, "ldl_c", "LDL-C", "400", "mg/dL", date="10/13/2026"),
        ]
        home, _, got = verdicts(old, rows)
        self.assertEqual((got[1]["status"], got[2]["status"]), ("ok", "check"))
        card, _ = helpers.run(home, "card")
        (waiting,) = card["held"]["rows"]
        self.assertEqual(waiting["status_text"], "LDL-C 100 → 400 mg/dL since Oct 1: check it was read right.")


class SkipTest(unittest.TestCase):
    def test_the_first_value_is_never_held(self):
        _, _, rows = verdicts([], [row(1, "ldl_c", "LDL-C", "2.9", "mmol/L")])
        self.assertEqual(rows[1]["status"], "ok")

    def test_censored_values_are_never_fold_compared(self):
        crp = [stored("hs_crp", 3.0, "2026-10-17", "mg/L")]
        _, _, rows = verdicts(crp, [row(1, "hs_crp", "HS-CRP", "<0.3", "mg/L")])
        self.assertEqual(rows[1]["status"], "ok")
        egfr = [stored("egfr", 90, "2026-10-17", "mL/min/1.73m2", written=">90", qualifier=">")]
        _, _, rows = verdicts(egfr, [row(1, "egfr", "EGFR", "40", "mL/min/1.73m2")])
        self.assertEqual(rows[1]["status"], "ok")
        egfr_plain = [stored("egfr", 90, "2026-10-17", "mL/min/1.73m2")]
        _, _, rows = verdicts(egfr_plain, [row(1, "egfr", "EGFR", "40", "mL/min/1.73m2")])
        self.assertEqual(rows[1]["status"], "check")

    def test_lpa_is_never_compared_across_mass_and_molar(self):
        molar = [stored("lpa_molar", 38, "2026-10-17", "nmol/L")]
        _, _, rows = verdicts(molar, [row(1, "lpa_mass", "LIPOPROTEIN (A)", "100", "mg/dL")])
        self.assertEqual(rows[1]["status"], "ok")

    def test_a_value_the_user_fixed_is_theirs(self):
        home, rid, rows = verdicts(LDL, [row(1, "ldl_c", "LDL-C", "400", "mg/dL")])
        self.assertEqual(rows[1]["status"], "check")
        out, _ = helpers.run(home, "fix-row", rid, "1", "400", "mg/dL")
        self.assertEqual(out["row"]["status"], "ok")

    def test_imports_are_never_checked(self):
        import test_apple_health as ah

        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only() + [stored("weight", 90.0, "2026-10-20", "kg")])
        line = ah.rec(ah.HK + "BodyMass", "140", "2026-10-28 06:00:00 -0500", unit="kg")
        out, _ = ah.run_import(home, ah.make_zip([line]))
        self.assertEqual(out["added"], 1, out)


class WaitTest(unittest.TestCase):
    def test_a_held_row_waits_and_one_tap_saves_it(self):
        home, rid, rows = verdicts(
            LDL, [row(1, "ldl_c", "LDL-C", "400", "mg/dL"), row(2, "hdl_c", "HDL", "51", "mg/dL")]
        )
        card, _ = helpers.run(home, "card")
        (waiting,) = card["held"]["rows"]
        self.assertEqual((waiting["row"], waiting["savable"], waiting["fixable"]), (1, True, True))
        self.assertEqual(waiting["status"], "check")
        self.assertEqual(card["intake"]["text"], "Added 1 value from your Oct 14 lab report · 1 to check")
        out, code = helpers.run(home, "approve", rid, "1", "--via", "window")
        self.assertEqual((code, out["approved"]), (0, 1), out)


class DataTest(unittest.TestCase):
    def test_the_fold_limits_are_the_evidences(self):
        """The engine's dictionary (the copy under test), not the repo file."""
        from vitruvian import dictionary

        got = {m["id"]: m["change_fold"] for m in dictionary.metrics() if "change_fold" in m}
        self.assertEqual(got, EVIDENCE_FOLDS)

    def test_every_limit_cites_the_evidence(self):
        with open(os.path.join(helpers.REPO, "data", "sources.json"), encoding="utf-8") as f:
            sources = json.load(f)
        self.assertEqual({c["pmid"] for c in sources["change_check"]["method"]}, {"16873298", "27001492", "21958344"})
        for mid in EVIDENCE_FOLDS:
            block = sources["metrics"][mid]["change_check"]
            self.assertTrue(block["sources"] and block["rcv_99_9"] and block["confidence"], mid)
        for mid, pmids in EVIDENCE_PMIDS.items():
            self.assertEqual({s["pmid"] for s in sources["metrics"][mid]["change_check"]["sources"]}, pmids, mid)
        with open(os.path.join(helpers.REPO, "README.md"), encoding="utf-8") as f:
            readme = f.read()
        for pmid in ("16873298", "27001492", "21958344", "29941472", "37525518", "22762315", "32020062"):
            self.assertIn(pmid, readme)

    def test_the_wording_never_judges(self):
        with open(os.path.join(helpers.REPO, "python", "vitruvian", "change_check.py"), encoding="utf-8") as f:
            source = f.read()
        messages = re.findall(r'f"([^"]*)"', source) + re.findall(r'CHECK = "([^"]*)"', source)
        self.assertTrue(messages)
        for m in messages:
            self.assertIsNone(JUDGMENT.search(m), m)


if __name__ == "__main__":
    unittest.main()
