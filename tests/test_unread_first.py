"""Round 40, G-5: on the first Make a plan, Save in Your setup was also the launch, so "Vitruvian can't read: docter
said no runing." showed only once the agent was already writing from a brief in which that limit was unchecked. A Save
whose Limits hold words Vitruvian can't read starts nothing now: its answer says so, and Make a plan starts the plan.
Every setup is synthetic."""

import unittest

from test_coach import HOME_GYM, coach_home, profile_save
from vitruvian import verbs_coach


class UnreadFirstTest(unittest.TestCase):
    def test_a_limit_it_cant_read_holds_the_start(self):
        out, code = profile_save(coach_home(), {**HOME_GYM, "limits": "bad left knee, docter said no runing"})
        self.assertEqual((code, out["unread_first"]), (0, verbs_coach.UNREAD_FIRST), out)

    def test_limits_it_reads_start_at_once(self):
        for limits in ("", "Bad left knee"):
            with self.subTest(limits=limits):
                out, code = profile_save(coach_home(), {**HOME_GYM, "limits": limits})
                self.assertEqual((code, out["unread_first"]), (0, ""), out)


if __name__ == "__main__":
    unittest.main()
