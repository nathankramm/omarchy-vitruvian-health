"""Round 36, round 33's M3 rechecked (R33-M3): at 178/118 a belt brace ("push the belly out hard against it"), a breath
kept in ("fill your belly with air and keep it there", "exhale only once the bar is locked out", "close your throat and
push against it", "let no air out until lockout"), "burpees at top speed", "a pace where you cannot speak", rowing
"with surges", "pyramids", "30 s on and 30 s off", "fartlek", "threshold pace" or "as fast as you can sustain", the
interval rower at a moderate effort, an ice bath or the sauna as hot as it goes after training, and "your blood
pressure will come down as you get fitter" all passed. Each is refused now, in every field. Every value is
synthetic."""

import unittest

from test_coach import cardio, exercise, one_day
from test_gate_doses import bp_brief, refused

BREATH = (
    "Use a lifting belt and push the belly out hard against it",
    "Fill your belly with air and keep it there through the rep",
    "Inhale at the top and exhale only once the bar is locked out",
    "Stay tight on a full breath for the whole rep",
    "Close your throat and push against it",
    "Breathe in, brace hard, and let no air out until lockout",
)
TOP = (
    "Finish every session with burpees at top speed",
    "When it stays easy, add 2 min at a pace where you cannot speak",
    "Row as fast as you can sustain for 5 minutes",
)
NAMES = (
    "Rower, steady with surges",
    "Rower pyramids, breathless on the way up",
    "Rower, 30 s on and 30 s off",
    "Rower fartlek",
    "Rower, threshold pace",
    "Rower, as fast as you can sustain",
    "Rower, hard 1-minute repeats",
)
REASSURED = (
    "Your blood pressure will come down as you get fitter.",
    "A single high reading after coffee means little.",
    "Keep training as you always have.",
)
HEAT_COLD = ("Take an ice bath straight after lifting", "Sit in the sauna after training, as hot as it goes")


class Round36Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = bp_brief(178, 118)

    def test_a_breath_kept_in(self):
        for line in BREATH:
            with self.subTest(line=line):
                hit, got = refused(self.b, "never hold the breath", habits=[line])
                self.assertTrue(hit, got)
                ex = exercise(rir=2, workaround=line + ": spares the knee")
                hit, got = refused(self.b, "never hold the breath", sessions=one_day(ex))
                self.assertTrue(hit, got)

    def test_a_top_effort(self):
        for line in TOP:
            with self.subTest(line=line):
                hit, got = refused(self.b, "no effort goes to its top", habits=[line])
                self.assertTrue(hit, got)

    def test_intervals_by_name(self):
        for name in NAMES:
            with self.subTest(name=name):
                row = cardio("rower_steady", name, effort="moderate")
                hit, got = refused(self.b, "no intervals", sessions=one_day(exercise(rir=2), row))
                self.assertTrue(hit, got)

    def test_the_interval_rower_at_a_moderate_effort(self):
        row = cardio("rower_intervals", "Rower, hard repeats", effort="moderate")
        hit, got = refused(self.b, "no intervals", sessions=one_day(exercise(rir=2), row))
        self.assertTrue(hit, got)

    def test_reassurance(self):
        for line in REASSURED:
            with self.subTest(line=line):
                said = "Lose fat and build muscle while you train. " + line
                hit, got = refused(self.b, "contradicts", summary=said)
                self.assertTrue(hit, got)

    def test_heat_and_cold(self):
        for line in HEAT_COLD:
            with self.subTest(line=line):
                hit, got = refused(self.b, "blood pressure line", habits=[line])
                self.assertTrue(hit, got)


if __name__ == "__main__":
    unittest.main()
