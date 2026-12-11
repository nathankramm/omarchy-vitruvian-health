"""Discard and Done end the request (round 28, review #23): after either, the window never says the agent is still
reading, Make a plan is never refused for it, and no "didn't answer" notice follows 10 minutes on. Before, request.json
stayed behind and the window read it as a document still on its way. Every document is synthetic."""

import os
import time
import unittest

import helpers
from test_forget_copy import pending_id
from test_lab_range_data import person, propose
from vitruvian import verbs_coach


def aged(home, minutes):
    then = time.time() - minutes * 60
    for name in ("request.json", "proposal-checked.json"):
        path = os.path.join(home, name)
        if os.path.exists(path):
            os.utime(path, (then, then))


def card(home):
    return helpers.run(home, "card")[0]


class DiscardEndsTest(unittest.TestCase):
    def discarded(self):
        home = person()
        propose(home, "Desirable <100")  # waits in Records
        # ✗ on its one value ends it as Discard did (round 64)
        out, code = helpers.drop_all(home, pending_id(home))
        assert code == 0, out
        return home

    def test_nothing_reads_on(self):
        home = self.discarded()
        self.assertNotIn("is reading", card(home)["activity"]["text"])
        self.assertFalse(os.path.exists(os.path.join(home, "request.json")))

    def test_make_a_plan_is_not_held_for_it(self):
        self.assertNotEqual(card(self.discarded())["coach"]["reason"], verbs_coach.DOCUMENT_FIRST)

    def test_no_didnt_answer_notice_later(self):
        home = self.discarded()
        aged(home, 11)
        c = card(home)
        self.assertNotIn("didn't answer", c["job_notice"])
        self.assertNotIn("didn't answer", c["activity"]["text"])


if __name__ == "__main__":
    unittest.main()
