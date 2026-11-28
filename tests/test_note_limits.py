"""A ban or a cap typed in the experience note holds the plan, as one in Limits does (round 33, M9; widens round 25's
review #11). "No deadlifts. Never lift over 20 lb." in the note offered deadlifts under "limits ✓" and read nothing; a
clause of the note that Limits would read as a ban, a cap or a ruled-out move is now read with Limits."""

import unittest

from test_coach import coach_home, exercise, one_day, save_profile, valid_plan
from vitruvian import plan, profile

NOTE = "No deadlifts. Never lift over 20 lb."
GYM = {"where": {"kind": "gym", "place": ""}, "equipment": {k: True for k in profile.commercial_gym()}}


class NoteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = save_profile(coach_home(), experience={"level": "3+", "note": NOTE}, **GYM)

    def test_the_brief_leaves_the_deadlift_out(self):
        self.assertNotIn("barbell_deadlift", {e["id"] for e in self.b["exercises"]})

    def test_a_deadlift_is_refused(self):
        got = plan.check(valid_plan(self.b, sessions=one_day(exercise("barbell_deadlift", "Deadlift"))), self.b)
        self.assertTrue(any("rule out" in r for r in got), got)

    def test_the_cap_holds(self):
        ex = exercise("db_goblet_squat", "Goblet squat", load="40 lb")
        got = plan.check(valid_plan(self.b, sessions=one_day(ex)), self.b)
        self.assertTrue(any("above the limit" in r for r in got), got)

    def test_a_note_with_no_limit_reads_nothing(self):
        prof = {"limits": "", "experience": {"level": "3+", "note": "I never miss a Monday and love rowing."}}
        self.assertEqual(profile.limits_text(prof), "")


if __name__ == "__main__":
    unittest.main()
