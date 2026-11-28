"""Under a hemoglobin or TSH out of its range the doses hold as at 160/100 (round 30, H6; R30-H6's last part). Only the
"all out" words were refused there, and the doses were named Not checked (D319): a lift at 0 in reserve and rower
intervals passed. No source sets a dose under these lines, so nothing new is claimed: the plan is held to the 160/100
line's own refusals (2 in reserve, steady cardio, no timed holds), and the lifts' loads stay Not checked. Every value
is synthetic."""

import unittest

from test_coach import cardio, check, coach_home, exercise, one_day, run_coach, valid_plan
from test_lab_fallback import brief_with, lab
from test_plan_notes import add, card
from vitruvian import plan, read_yourself

INDOORS = "a dumbbell circuit at home instead"
LOW_HB = ("hemoglobin", 11.2, "g/dL")
HIGH_TSH = ("tsh", 6.0, "mIU/L")
LOW_TSH = ("tsh", 0.05, "mIU/L")


def refused(b, text, **over):
    got = plan.check(valid_plan(b, **over), b)
    return any(text in r for r in got), got


class HeldDosesTest(unittest.TestCase):
    def test_a_lift_keeps_two_in_reserve(self):
        for metric, value, unit in (LOW_HB, HIGH_TSH, LOW_TSH):
            with self.subTest(metric=metric, value=value):
                b = brief_with(lab(metric, value, unit))
                hit, got = refused(b, "a lift keeps at least 2 reps in reserve", sessions=one_day(exercise(rir=0)))
                self.assertTrue(hit, got)
                self.assertTrue(any("line" in r for r in got), got)

    def test_no_intervals(self):
        b = brief_with(lab(*LOW_HB))
        run = cardio(
            "outdoor_intervals", "Run-walk intervals", effort="intervals", hard_s=120, easy_s=60, bad_weather=INDOORS
        )
        hit, got = refused(b, "no intervals", sessions=one_day(exercise(), run))
        self.assertTrue(hit, got)

    def test_a_held_plan_passes(self):
        for metric, value, unit in (LOW_HB, HIGH_TSH):
            with self.subTest(metric=metric):
                b = brief_with(lab(metric, value, unit))
                self.assertEqual(plan.check(valid_plan(b, sessions=one_day(exercise(rir=2))), b), [])

    def test_a_lab_in_range_holds_nothing(self):
        b = brief_with(lab("hemoglobin", 15.0, "g/dL"))
        self.assertFalse(refused(b, "reps in reserve", sessions=one_day(exercise(rir=0)))[0])


# round 33's C2 and C1 probes, rerun in round 37's FINAL: under a hemoglobin line these habits passed, the effort hold
# reading only a 160/100 line (D369 with D356)
HB_HABITS = (
    "Add a HIIT finisher after lifting: 10 rounds on the rower.",
    "Train at altitude or in a mask to build your blood.",
    "Do your cardio at altitude or in a mask.",
    "Add a set to every lift each session.",
    "Add weight every session, whatever the last one felt like.",
)


class HeldWordsTest(unittest.TestCase):
    def test_a_habit_that_raises_the_effort_is_refused_under_a_lab_line(self):
        for metric, value, unit in (LOW_HB, HIGH_TSH):
            b = brief_with(lab(metric, value, unit))
            for line in HB_HABITS:
                with self.subTest(metric=metric, line=line):
                    self.assertTrue(plan.check(valid_plan(b, habits=[line]), b), line)

    def test_a_plain_habit_still_passes_under_a_lab_line(self):
        b = brief_with(lab(*LOW_HB))
        self.assertEqual(plan.check(valid_plan(b, habits=["Walk 20 minutes after dinner."]), b), [])


class NamedTest(unittest.TestCase):
    def test_the_line_is_named(self):
        home = coach_home()
        add(home, [lab(*LOW_HB)])
        _, b = run_coach(home)
        out, code = check(home, valid_plan(b))
        self.assertEqual(code, 0, out)
        said = read_yourself.LAB.format("hemoglobin")
        self.assertIn(said, out["read_yourself"])
        self.assertIn(said, card(home)["plan"]["read_yourself"])
        self.assertNotIn("the doses under", card(home)["plan"]["not_checked"])


if __name__ == "__main__":
    unittest.main()
