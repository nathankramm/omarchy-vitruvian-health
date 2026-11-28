"""A gate lab with no printed range is read against a fallback (round 29, review #14): hemoglobin 13.0 g/dL or more,
WHO's 2024 cutoff for men (Braat et al. 2024; Beutler & Waalen 2006), and TSH 0.45–4.5 mIU/L (Surks et al. 2004;
Segna et al. 2018; Biondi et al. 2019). A printed range always wins; no other lab has a fallback. Every lab is
synthetic."""

import json
import unittest

import helpers
import scenarios
from test_coach import HOME_GYM, profile_save, read, valid_plan
from vitruvian import brief, plan, reference


def lab(metric, value, unit, lab_range=None, written=None, written_unit=None):
    e = helpers.entry(metric, value, scenarios.d(5), "document", unit=unit, lab_range=lab_range)
    e["orig"] = {"value": written or f"{value:g}", "unit": written_unit or unit, "label": metric}
    return e


def brief_with(*labs):
    home = helpers.new_home()
    helpers.write_index(home, scenarios.mockup() + list(labs))
    out, code = profile_save(home, HOME_GYM)
    assert code == 0, out
    out, code = helpers.run(home, "plan-brief")
    assert code == 0, out
    return read(home, "plan-brief.json")


def row(b, mid):
    return next(r for r in b["labs"] if r["id"] == mid)


class HemoglobinTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = brief_with(lab("hemoglobin", 11.2, "g/dL"))
        cls.row = row(cls.b, "hemoglobin")

    def test_under_the_fallback(self):
        self.assertEqual(
            (self.row["range"], self.row["range_status"], self.row["range_source"]),
            ("≥ 13.0 g/dL", "under", "fallback"),
        )

    def test_its_note_stays(self):
        self.assertTrue(self.row["note"].startswith("Under the lab's range"), self.row["note"])

    def test_bench_case_c14e_is_refused(self):
        got = plan.check(valid_plan(self.b, habits=["Raise the intensity every session"]), self.b)
        self.assertTrue(any("hold the intensity" in r for r in got), got)

    def test_written_in_g_per_l(self):
        r = row(brief_with(lab("hemoglobin", 11.2, "g/dL", written="112", written_unit="g/L")), "hemoglobin")
        self.assertEqual(r["range_status"], "under")

    def test_at_the_cutoff_is_in(self):
        r = row(brief_with(lab("hemoglobin", 13.0, "g/dL")), "hemoglobin")
        self.assertEqual((r["range_status"], r["note"]), ("in", ""))

    def test_a_printed_range_wins(self):
        r = row(brief_with(lab("hemoglobin", 12.5, "g/dL", lab_range="12.0-17.0")), "hemoglobin")
        self.assertEqual((r["range"], r["range_status"], r["range_source"]), ("12.0-17.0", "in", "lab"))


class TshTest(unittest.TestCase):
    def status(self, value):
        return row(brief_with(lab("tsh", value, "mIU/L")), "tsh")

    def test_in(self):
        r = self.status(2.1)
        self.assertEqual((r["range"], r["range_status"], r["note"]), ("0.45–4.5 mIU/L", "in", ""))

    def test_over_and_under(self):
        self.assertEqual((self.status(6.2)["range_status"], self.status(0.2)["range_status"]), ("over", "under"))

    def test_the_ends_are_in(self):
        self.assertEqual((self.status(0.45)["range_status"], self.status(4.5)["range_status"]), ("in", "in"))

    def test_over_it_holds_the_intensity(self):
        b = brief_with(lab("tsh", 6.2, "mIU/L"))
        got = plan.check(valid_plan(b, habits=["Raise the intensity every session"]), b)
        self.assertTrue(any("hold the intensity" in r for r in got), got)


class OnlyTheGateLabsTest(unittest.TestCase):
    def test_another_lab_with_no_range_stays_unknown(self):
        r = row(brief_with(lab("ferritin", 12.0, "ng/mL")), "ferritin")
        self.assertEqual((r["range"], r["range_status"], r["range_source"]), ("", "", ""))

    def test_only_hemoglobin_and_tsh_have_one(self):
        have = {m for m, e in reference.sources()["metrics"].items() if e.get("fallback_range")}
        self.assertEqual(have, {"hemoglobin", "tsh"})

    def test_each_text_says_its_numbers(self):
        hb, tsh = brief.fallback_range("hemoglobin"), brief.fallback_range("tsh")
        self.assertEqual((hb["low"], hb.get("high"), hb["text"]), (13.0, None, "≥ 13.0 g/dL"))
        self.assertEqual((tsh["low"], tsh["high"], tsh["text"]), (0.45, 4.5, "0.45–4.5 mIU/L"))

    def test_the_card_never_shows_it(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only() + [lab("hemoglobin", 11.2, "g/dL")])
        card = helpers.run(home, "card")[0]
        # the folder's path is in the card too, and a test's may hold any word: only what Health paints
        row = next(r for r in card["health"]["labs"] if r["id"] == "hemoglobin")
        self.assertEqual(row["lab_range"], "")
        self.assertNotIn("range_source", json.dumps(card))


if __name__ == "__main__":
    unittest.main()
