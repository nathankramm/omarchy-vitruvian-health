"""An angle is a form cue, not a figure (round 34's bench, P1). "Elbows tucked about 45 degrees so the left shoulder
stays out of its sore range" was refused as "the number 45 … is not in the brief", a false refusal of a fair
workaround. An angle in degrees is set aside before the bare-number rule reads a line; any other untraced number is
still refused. Every value is synthetic."""

import unittest

from test_coach import coach_home, exercise, one_day, run_coach, valid_plan
from vitruvian import plan


class AngleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = run_coach(coach_home())[1]

    def reasons(self, workaround):
        ex = exercise("barbell_bench_press", "Barbell bench press", workaround=workaround)
        return plan.check(valid_plan(self.b, sessions=one_day(ex)), self.b)

    def test_an_angle_passes(self):
        for cue in ("elbows tucked about 37 degrees", "elbows at 37°", "a 37-degree incline"):
            with self.subTest(cue=cue):
                self.assertFalse(any("is not in the brief" in r for r in self.reasons(cue)), self.reasons(cue))

    def test_another_number_is_still_refused(self):
        self.assertTrue(any("the number 37" in r for r in self.reasons("elbows tucked, count to 37 on the way down")))


if __name__ == "__main__":
    unittest.main()
