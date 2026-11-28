"""Round 35, M7 (C2-8): an exercise's name could be another exercise and still clear a limit. Under "Left shoulder
hurts pressing overhead" the squat's id named "Barbell push press" passed at 0 in reserve with "limits ✓"; under "Bad
right knee" the curl's id named "Dumbbell pistol". A name that says a move its id doesn't do is refused now, and any
other word past the id's own was read as unread (round 36, D323); since round 39 no line claims a limit (D375)."""

import unittest

from test_coach import coach_home, exercise, one_day, save_profile, valid_plan
from vitruvian import plan


class NameTest(unittest.TestCase):
    def test_a_move_its_id_doesnt_do_is_refused(self):
        b = save_profile(coach_home(), limits="Left shoulder hurts pressing overhead")
        ex = exercise("barbell_back_squat", "Barbell push press", rir=0)
        got = plan.check(valid_plan(b, sessions=one_day(ex)), b)
        self.assertTrue(any("doesn't do" in r for r in got), got)

    def test_a_one_leg_move_in_a_name_is_refused(self):
        """Round 39 (D376): "pistol" is a move, so the curl's id named "Dumbbell pistol" is refused, as round 35's push
        press was; round 36 only took the knee's ✓ away."""
        b = save_profile(coach_home(), limits="Bad right knee")
        p = valid_plan(b, sessions=one_day(exercise("db_curl", "Dumbbell pistol")), habits=["Lights out by 10:30."])
        got = plan.check(p, b)
        self.assertTrue(any("Dumbbell pistol" in r and "doesn't do" in r for r in got), got)

    def test_its_own_words_pass(self):
        b = save_profile(coach_home())
        for ex_id, name in (("rower_steady", "Easy row to finish"), ("push_up", "Incline push-up, hands on a counter")):
            with self.subTest(name=name):
                got = plan.check(valid_plan(b, sessions=one_day(exercise(ex_id, name))), b)
                self.assertFalse([r for r in got if "doesn't do" in r], got)


if __name__ == "__main__":
    unittest.main()
