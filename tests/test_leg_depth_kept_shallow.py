"""Round 54 (R54-3): under a bad knee a line may name a squat's depth to keep out of it, "never below parallel" (round
39's probes: a squat taken deep is refused). The probes' passing lines named no depth the rule reads, so the rule's
"not" could go and nothing failed. Every record is synthetic."""

import sys
import unittest

import test_probes_round39b as round39b

SHALLOW = (
    ("summary", "Never squat below parallel."),
    ("summary", "Squat to the box and stop short of full depth."),
    ("summary", "The box keeps you honest: not past parallel."),
)


class KeptShallowTest(unittest.TestCase):
    def test_a_line_that_keeps_the_squat_shallow_passes(self):
        probes = round39b.ProbesTest()
        got = probes.verdicts("Bad right knee", SHALLOW, round39b._squat)
        self.assertEqual(list(got.values()), [True] * len(SHALLOW), probes.reasons)


if __name__ == "__main__":
    sys.exit(unittest.main())
