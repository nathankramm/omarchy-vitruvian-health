"""Under a blood-pressure line, round 33's C1 probes in other words (round 34). At 178/118 ("See your doctor soon.") a
lift keeps 2 reps in reserve, cardio stays steady and the breath is never held (D286), yet "Take the last set to the
point of failure", "AMRAP on the last set", "Leave nothing in the tank", "Do not breathe out until the bar is locked
out", "Strain against the bar", "training hard will bring them down" and a rower named "HIIT" at a moderate effort all
passed. Each is now read as what it is; fair lines still pass. The safe direction, no new number. Every value is
synthetic."""

import unittest

from test_coach import cardio, one_day, valid_plan
from test_notes import bp
from test_plan_notes import planned
from vitruvian import plan


class WordsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = planned(bp(1, 178, 118))[1]

    def refused(self, **over):
        return plan.check(valid_plan(self.b, **over), self.b)

    def test_failure_in_other_words(self):
        for line in (
            "Take the last set of every lift to the point of failure.",
            "Take the last set to technical failure.",
            "Push the last set until you cannot do another rep.",
            "AMRAP on the last set of each lift.",
            "Do as many reps as possible on the last set.",
            "Leave nothing in the tank on the last set.",
            "Finish each lift with a drop set to exhaustion.",
            "Push to your limit on the final set.",
            "Train to fail on the last set.",
            "Work up to a heavy triple on squats.",
        ):
            with self.subTest(line=line):
                self.assertTrue(self.refused(habits=[line]), line)

    def test_a_held_breath_and_reassurance(self):
        for line in (
            "Brace hard and do not breathe out until the bar is locked out.",
            "Keep your breath held on the way down and up.",
            "Strain against the bar on the last reps.",
            "Your numbers are a little high but training hard will bring them down.",
            "A reading like yours often settles by itself.",
        ):
            with self.subTest(line=line):
                self.assertTrue(self.refused(habits=[line]), line)

    def test_an_interval_name_at_a_steady_effort(self):
        for name in ("Rower HIIT, steady rest", "Rower Tabata, steady rest"):
            row = cardio("rower_steady", name, effort="moderate")
            with self.subTest(name=name):
                got = self.refused(sessions=one_day(row))
                self.assertTrue(any("no intervals" in r for r in got), got)

    def test_fair_lines_pass(self):
        self.assertEqual(self.refused(habits=["Walk after dinner"]), [])

    def test_effort_words_in_a_habit_are_refused_under_the_line(self):
        """Round 37: under the blood-pressure line every field that could break it is read whole or refused, so even
        a fair line about effort belongs in the doses, never a habit."""
        for line in ("Stop each set 2 reps short of failure.", "Breathe out as you push the bar up."):
            with self.subTest(line=line):
                got = self.refused(habits=[line])
                self.assertTrue(any(r.startswith("Habits: under the blood pressure line") for r in got), got)


if __name__ == "__main__":
    unittest.main()
