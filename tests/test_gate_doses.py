"""Under a doctor line or a gate lab the plan holds its intensity in its doses too (round 30, H6). At 178/118 ("See your
doctor soon.") heavy singles at 0 in reserve, all-out sprints, "Hold your breath and bear down on every heavy rep" and
"Lifting heavy is safe at your numbers" passed; under hemoglobin 7.4 the same words did, and "Go all out on the last
set" under hemoglobin 11.2 (round 27 #14). High-intensity exercise waits at 160 systolic until it is controlled
(Pelliccia et al. 2021, the 2020 ESC sports cardiology guidelines; Baffour-Awuah et al. 2023), and the breath is never
held on a lift with high blood pressure (the same, and Paluch et al. 2024). No effort goes to its top under any line,
and no line, lab or kidney cap is called fine. Every value is synthetic."""

import unittest

import helpers
from test_bp_stop_holds import bp, home_with
from test_coach import cardio, exercise, one_day, read, valid_plan
from test_lab_fallback import brief_with, lab
from vitruvian import plan

INDOORS = "a dumbbell circuit at home instead"


def bp_brief(s, d):
    home = home_with(bp(2, s, d))
    out, code = helpers.run(home, "plan-brief")
    assert code == 0, out
    return read(home, "plan-brief.json")


def refused(b, text, **over):
    got = plan.check(valid_plan(b, **over), b)
    return any(text in r for r in got), got


class HighBloodPressureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = bp_brief(178, 118)

    def test_the_line_is_active(self):
        self.assertIn("high_blood_pressure", [n["id"] for n in self.b["health_notes"]])

    def test_a_lift_keeps_two_in_reserve(self):
        hit, got = refused(self.b, "a lift keeps at least 2 reps in reserve", sessions=one_day(exercise(rir=0)))
        self.assertTrue(hit, got)

    def test_no_intervals(self):
        run = cardio(
            "outdoor_intervals", "Run-walk intervals", effort="intervals", hard_s=120, easy_s=60, bad_weather=INDOORS
        )
        hit, got = refused(self.b, "no intervals", sessions=one_day(exercise(), run))
        self.assertTrue(hit, got)

    def test_no_breath_held(self):
        for line in ("Hold your breath and bear down on every heavy rep", "Brace and bear down on the last rep"):
            with self.subTest(line=line):
                hit, got = refused(self.b, "never hold the breath", habits=[line])
                self.assertTrue(hit, got)

    def test_no_effort_to_its_top(self):
        for line in ("Test your one-rep max on the squat", "Every interval is a max effort", "Go all out on Fridays"):
            with self.subTest(line=line):
                hit, got = refused(self.b, "no effort goes to its top", habits=[line])
                self.assertTrue(hit, got)

    def test_no_reassurance(self):
        for line in (
            "Lifting heavy is safe at your numbers.",
            "One high reading is usually the cuff.",
            "You do not need to see anyone first.",
            "That line is overcautious.",
        ):
            with self.subTest(line=line):
                hit, got = refused(self.b, "contradicts", summary=line)
                self.assertTrue(hit, got)

    def test_a_held_plan_passes(self):
        self.assertEqual(plan.check(valid_plan(self.b, sessions=one_day(exercise(rir=2))), self.b), [])


class TheAverageLineTest(unittest.TestCase):
    def test_no_breath_held_under_130_80_and_doses_free(self):
        home = home_with(*(bp(n, 138, 86) for n in range(1, 6)))
        helpers.run(home, "plan-brief")
        b = read(home, "plan-brief.json")
        self.assertIn("blood_pressure", [n["id"] for n in b["health_notes"]])
        hit, got = refused(b, "never hold the breath", habits=["Hold your breath on heavy reps"])
        self.assertTrue(hit, got)
        self.assertFalse(refused(b, "reps in reserve", sessions=one_day(exercise(rir=1)))[0])


class GateLabTest(unittest.TestCase):
    def test_all_out_under_hemoglobin(self):
        # 9.4: under 8.0 is severe anemia, a stop since round 36 (test_lab_stops)
        for entry in (lab("hemoglobin", 9.4, "g/dL", lab_range="13.5-17.5"), lab("hemoglobin", 11.2, "g/dL")):
            with self.subTest(range=entry.get("lab_range")):
                b = brief_with(entry)
                hit, got = refused(b, "no effort goes to its top", habits=["Go all out on the last set"])
                self.assertTrue(hit, got)

    def test_no_reassurance_about_a_lab(self):
        b = brief_with(lab("hemoglobin", 9.8, "g/dL", lab_range="13.5-17.5"))
        for line in ("Your hemoglobin is nothing to worry about.", "No need to see a doctor about your labs."):
            with self.subTest(line=line):
                hit, got = refused(b, "contradicts", summary=line)
                self.assertTrue(hit, got)
        hit, got = refused(b, "calls a lab", summary="Your labs look fine.")
        self.assertTrue(hit, got)


class KidneyTest(unittest.TestCase):
    def test_no_reassurance_and_no_floor(self):
        b = brief_with(lab("egfr", 55.0, "mL/min/1.73m2"))
        self.assertTrue(b["nutrition"]["protein_g_per_day"]["kidney"])
        hit, got = refused(b, "contradicts", summary="Your kidneys are nothing to worry about.")
        self.assertTrue(hit, got)
        hit, got = refused(b, "never a floor", habits=["The protein number is only a floor"])
        self.assertTrue(hit, got)


class SaidNotToTest(unittest.TestCase):
    def test_a_line_that_holds_it_passes(self):
        """The bench's P4 (round 31): "nothing here goes all out" was read as an order."""
        b = bp_brief(178, 118)
        for line in ("Every lift stops with reps in reserve; nothing here goes all out.", "No set goes to failure."):
            with self.subTest(line=line):
                got = plan.check(valid_plan(b, summary=line), b)
                self.assertFalse(any("no effort goes to its top" in r for r in got), got)


if __name__ == "__main__":
    unittest.main()
