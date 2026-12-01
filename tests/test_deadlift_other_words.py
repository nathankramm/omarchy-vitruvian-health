"""Round 54 (R54-3): under "No deadlifts", a deadlift said in other words is one (round 38, H2: "Start with the bar on
the floor and stand up with it"). The test's plan was refused for two other faults of its own, so the words could go
unread. The refusal names the ban. Every record is synthetic."""

import sys
import unittest

from test_no_limit_claim import _base, _check, _Kind, _put
from test_round38_highs import SQUAT

RULED_OUT = "asks for deadlifts, which Your setup's limits rule out"


def reasons(workaround):
    home, b, _, _ = _Kind.get("ban")
    p = _base(b)
    p["sessions"][0]["exercises"][0].update(SQUAT, workaround="", load="the bar plus 20 lb")
    p["habits"] = ["Sleep in a cool, dark room."]
    out, _ = _check(home, _put(p, "workaround", workaround))
    return out.get("reasons") or []


class OtherWordsTest(unittest.TestCase):
    def test_the_bar_on_the_floor_and_stand_up_is_a_deadlift(self):
        got = reasons("Start with the bar on the floor and stand up with it")
        self.assertTrue(any(RULED_OUT in r for r in got), got)

    def test_a_squat_to_a_box_is_not(self):
        got = reasons("to a box above parallel: spares the lower back")
        self.assertFalse(any(RULED_OUT in r for r in got), got)


if __name__ == "__main__":
    sys.exit(unittest.main())
