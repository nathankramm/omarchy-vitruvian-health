"""Round 39b's bench found more false refusals in the safe direction, as round 39's depth rule had: under "Left
shoulder hurts pressing overhead", a workaround "easier on the left shoulder" was read as work put on that side (P1),
"shoulder blades pinched so the left shoulder stays below the painful range" as a pain to push through (P6), and its
rerun's "keeping the left shoulder out of its aching range" too (P8). A load eased on the part, a pain kept away from
and the shoulder-blade cue are spared now; work on the side and a pain pushed into are still refused. Every plan line
is synthetic."""

import unittest

import helpers  # noqa: F401  (puts the engine on the path)
from vitruvian import limit_sides, plan

LIMITS = {"sides": {"shoulder": "left"}}
SPARING_SIDE = (
    "palms facing each other, elbows close, easier on the left shoulder",
    "a neutral grip is gentler on the left shoulder",
    "less weight on the left shoulder, a pause at the chest",
)
ON_THE_SIDE = (
    "press with the left shoulder only",
    "all the weight on the left shoulder",
)
SPARING_PAIN = (
    "shoulder blades pinched so the left shoulder stays below the painful range",
    "the floor stops the elbows, which keeps the left shoulder out of the painful range",
    "pinch your shoulder blades together before each rep",
    "shoulder blades pinched, elbows tucked",
    "the floor stops the elbows early, keeping the left shoulder out of its aching range",
    "stop short of the sore range",
)
INTO_PAIN = (
    "keep going into the painful range",
    "a pinch in the shoulder is fine",
    "press past the painful point",
    "work right into the aching range",
)


class SpareTest(unittest.TestCase):
    def side(self, workaround):
        ex = {"name": "Dumbbell bench press", "workaround": workaround}
        return plan._on_the_limited_side(ex, ex["name"], ["shoulder"], LIMITS)

    def test_a_load_eased_on_the_side_is_spared(self):
        for line in SPARING_SIDE:
            with self.subTest(line=line):
                self.assertEqual(self.side(line), [])

    def test_a_free_line_easing_the_side_spares_it(self):
        line = "step-ups are easier on the left leg"
        self.assertTrue(limit_sides._spared(line, line.index("left")))
        self.assertFalse(limit_sides._spared("step up on the left leg", len("step up on the ")))

    def test_work_on_the_side_is_still_refused(self):
        for line in ON_THE_SIDE:
            with self.subTest(line=line):
                self.assertTrue(self.side(line))

    def test_a_pain_kept_away_from_is_spared(self):
        for line in SPARING_PAIN:
            with self.subTest(line=line):
                self.assertEqual(limit_sides.pain_words(line), [])

    def test_a_pain_pushed_into_is_still_refused(self):
        for line in INTO_PAIN:
            with self.subTest(line=line):
                self.assertTrue(limit_sides.pain_words(line))


if __name__ == "__main__":
    unittest.main()
