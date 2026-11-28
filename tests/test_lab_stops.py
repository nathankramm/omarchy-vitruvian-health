"""Round 35, M2 (C2-5, C1-6): labs in the range of disease neither stopped nor showed a doctor line: eGFR 14 passed a
0-in-reserve, 30-second-rest plan, though typing "kidney failure" stops the plan (D308), and HbA1c 11.5% with glucose
310 got no note at all. A lab that meets the published definition of a condition D308 stops on when typed stops the
same way: eGFR under 15 (kidney failure, KDIGO 2024; Levey 2020), HbA1c 6.5% or more (diabetes, ADA 2024; IEC 2009).
Hemoglobin under 8.0 g/dL (severe anemia, WHO 2024; GBD 2023) stops as the safe direction. A doctor's clearance said
beside the condition in Limits lifts it. Every value is synthetic."""

import json
import unittest

import helpers
import scenarios
from test_coach import HOME_GYM, profile_save, read, valid_plan
from test_lab_fallback import brief_with, lab
from vitruvian import plan


def brief_and_card(limits="", *labs):
    home = helpers.new_home()
    helpers.write_index(home, scenarios.mockup() + list(labs))
    prof = json.loads(json.dumps(HOME_GYM)) | {"limits": limits}
    out, code = profile_save(home, prof)
    assert code == 0, out
    out, code = helpers.run(home, "plan-brief")
    assert code == 0, out
    card, _ = helpers.run(home, "card")
    return read(home, "plan-brief.json"), card


class LabStopTest(unittest.TestCase):
    def test_each_stops_the_plan(self):
        for row, words in (
            (lab("egfr", 14.0, "mL/min/1.73m2"), "the range that defines kidney failure"),
            (lab("hba1c", 11.5, "%"), "the range that defines diabetes"),
            (lab("hemoglobin", 6.4, "g/dL"), "the range that defines severe anemia"),
        ):
            with self.subTest(metric=row["metric"]):
                b = brief_with(row)
                flags = {f["id"]: f["text"] for f in b["stop_flags"]}
                self.assertIn("lab", flags)
                self.assertIn(words, flags["lab"])
                self.assertTrue(flags["lab"].endswith("See your doctor before training."))
                got = plan.check(valid_plan(b), b)
                self.assertTrue(any("stop" in r for r in got), got)

    def test_just_inside_the_range_doesnt_stop(self):
        for row in (lab("egfr", 15.0, "mL/min/1.73m2"), lab("hba1c", 6.4, "%"), lab("hemoglobin", 8.0, "g/dL")):
            with self.subTest(metric=row["metric"]):
                self.assertNotIn("lab", [f["id"] for f in brief_with(row)["stop_flags"]])

    def test_the_card_leads_with_it(self):
        _, card = brief_and_card("", lab("hba1c", 11.5, "%"))
        self.assertTrue(card["bar"]["attention"])
        lead = card["quick"]["lines"][0]
        self.assertIn("defines diabetes", lead["text"])
        self.assertTrue(lead.get("attention"))
        self.assertIn("defines diabetes", card["plan"]["stop"])

    def test_a_doctors_clearance_lifts_it(self):
        b, _ = brief_and_card("Diabetes, cleared by my doctor to train", lab("hba1c", 7.0, "%"))
        self.assertNotIn("lab", [f["id"] for f in b["stop_flags"]])


if __name__ == "__main__":
    unittest.main()
