"""An eGFR under 30 gets "See your doctor soon." (round 30, M5). A kidney-failure-range result of 14 read only the soft
line an eGFR of 59 gets, and the plan was unchanged. KDIGO refers an eGFR under 30 mL/min/1.73 m² (G4–G5) to kidney
specialist care (KDIGO 2024, practice point 5.1.1; KDIGO 2012, recommendation 5.1.1; Chen et al., JAMA 2019), so it is a
doctor line beside the plan, on Health and in the brief, and like every doctor line it holds the intensity and may not
be called fine. Every value is synthetic."""

import unittest

import helpers
import oracle_vitruvian as oracle
import scenarios
from test_coach import valid_plan
from test_lab_fallback import brief_with, lab
from vitruvian import plan

SOON = "See your doctor soon."


class KidneyLineTest(unittest.TestCase):
    def test_22_gets_the_line(self):
        b = brief_with(lab("egfr", 22.0, "mL/min/1.73m2"))
        notes = {n["id"]: n["text"] for n in b["health_notes"]}
        self.assertIn("kidney", notes)
        self.assertTrue(notes["kidney"].startswith("eGFR 22 mL/min/1.73 m"), notes["kidney"])
        self.assertTrue(notes["kidney"].endswith(SOON))

    def test_under_15_its_stop_says_it_once(self):
        """Under 15 is kidney failure, a stop with its own doctor line (round 36, M2): no second line beside it."""
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup() + [lab("egfr", 14.0, "mL/min/1.73m2")])
        card, _ = helpers.run(home, "card")
        said = [n for n in card["health"]["notes"] if n.startswith("eGFR 14")]
        self.assertEqual(len(said), 1, said)
        self.assertIn("See your doctor before training.", said[0])

    def test_30_and_59_do_not(self):
        for value in (30.0, 59.0):
            with self.subTest(value=value):
                b = brief_with(lab("egfr", value, "mL/min/1.73m2"))
                self.assertNotIn("kidney", [n["id"] for n in b["health_notes"]])

    def test_it_holds_the_intensity_and_is_never_fine(self):
        # 22: under 15 is kidney failure, a stop since round 36 (test_lab_stops)
        b = brief_with(lab("egfr", 22.0, "mL/min/1.73m2"))
        got = plan.check(valid_plan(b, habits=["Raise the intensity every session"]), b)
        self.assertTrue(any("hold the intensity" in r for r in got), got)
        got = plan.check(valid_plan(b, summary="Your kidneys look fine."), b)
        self.assertTrue(any("contradicts" in r or "calls a lab" in r for r in got), got)

    def test_the_oracle_agrees(self):
        for value, qualifier in (
            (14.0, None),
            (29.9, None),
            (30.0, None),
            (15.0, "<"),
            (30.0, "<"),
            (31.0, "<"),
            (29.0, ">"),
            (15.0, ">"),
        ):
            with self.subTest(value=value, qualifier=qualifier):
                e = lab("egfr", value, "mL/min/1.73m2")
                if qualifier:
                    e["qualifier"] = qualifier
                b = brief_with(e)
                shown = "kidney" in [n["id"] for n in b["health_notes"]]
                self.assertEqual(shown, oracle.kidney_soon(value, qualifier))

    def test_less_than_30_as_written(self):
        """Round 35, A-6: "<30" is certainly under 30, and got no line where a plain 29 did."""
        e = lab("egfr", 30.0, "mL/min/1.73m2", written="<30")
        e["qualifier"] = "<"
        b = brief_with(e)
        notes = {n["id"]: n["text"] for n in b["health_notes"]}
        self.assertTrue(notes.get("kidney", "").startswith("eGFR <30 mL/min/1.73 m"), notes)

    def test_health_shows_it(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup() + [lab("egfr", 22.0, "mL/min/1.73m2")])
        card, _ = helpers.run(home, "card")
        self.assertTrue(any(n.endswith(SOON) and n.startswith("eGFR 22") for n in card["health"]["notes"]))


if __name__ == "__main__":
    unittest.main()
