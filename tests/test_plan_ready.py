"""Say when it's done (round 23): when the plan asked for passes, the card carries one line for the window to show
beside Make a plan, with the agent's name as everywhere; nothing else carries it."""

import os
import time
import unittest

import helpers
from test_coach import check, coach_home, read, run_coach, valid_plan
from test_run_gone import StandIn, unnamed
from vitruvian import runs

READY = "Your plan is ready. You can close Claude's window."


def coach_of(home, **kw):
    return helpers.run(home, "card", **kw)[0]["coach"]


def asked():
    home = coach_home()
    _, b = run_coach(home)
    return home, b


def passed(home, b):
    out, code = check(home, valid_plan(b))
    assert code == 0, out
    later = time.time() + 2
    os.utime(os.path.join(home, "plan-check.json"), (later, later))


class ReadyTest(unittest.TestCase):
    def test_none_while_the_plan_is_on_its_way(self):
        home, _ = asked()
        StandIn(self, read(home, "request.json")["request_id"])
        self.assertEqual(coach_of(home)["ready"], "")

    def test_the_line_once_it_passes(self):
        home, b = asked()
        passed(home, b)
        block = coach_of(home)
        self.assertEqual(block["ready"], READY)
        self.assertEqual((block["reason"], block["link"]), ("", ""))

    def test_with_no_agent_name_it_says_your_agent(self):
        home, b = asked()
        unnamed(home)
        passed(home, b)
        block = coach_of(home, env={"VITRUVIAN_AGENT_FILE": "/nonexistent/agent"})
        self.assertEqual(block["ready"], "Your plan is ready. You can close your agent's window.")

    def test_a_failed_draft_is_not_ready(self):
        home, b = asked()
        check(home, valid_plan(b, food="x" * 300))
        later = time.time() + 2
        os.utime(os.path.join(home, "plan-check.json"), (later, later))
        self.assertEqual(coach_of(home)["ready"], "")

    def test_a_closed_terminal_is_not_ready(self):
        home, _ = asked()
        then = time.time() - runs.GONE_SECONDS - 5
        os.utime(os.path.join(home, "request.json"), (then, then))
        self.assertEqual(coach_of(home)["ready"], "")

    def test_a_plan_from_before_the_request_is_not_this_ones(self):
        home, b = asked()
        passed(home, b)
        os.remove(os.path.join(home, "request.json"))
        out, code = helpers.run(home, "log-weight", "201", "lb", "--confirm")
        self.assertEqual(code, 0, out)
        run_coach(home)
        self.assertEqual(coach_of(home)["ready"], "")

    def test_a_check_older_than_the_request_is_not_its_answer(self):
        """A passing plan-check.json left from before the request (coach removes it; a removal can fail)."""
        home, _ = asked()
        StandIn(self, read(home, "request.json")["request_id"])
        with open(os.path.join(home, "plan-check.json"), "w", encoding="utf-8") as f:
            f.write('{"ok": true, "reasons": []}')
        then = os.path.getmtime(os.path.join(home, "request.json")) - 60
        os.utime(os.path.join(home, "plan-check.json"), (then, then))
        card, _ = helpers.run(home, "card")
        self.assertEqual((card["coach"]["ready"], card["waiting"]["coach"]), ("", True))

    def test_with_no_request_there_is_nothing_to_say(self):
        home = coach_home()
        self.assertEqual(coach_of(home)["ready"], "")


class WindowTest(unittest.TestCase):
    def test_the_window_says_it_beside_make_a_plan_until_closed(self):
        with open(os.path.join(helpers.REPO, "qml", "Panel.qml"), encoding="utf-8") as f:
            panel = f.read()
        self.assertIn('root.report("plan", "actions", card.coach.ready, true, ', panel)
        # round 78 (item 103): it stays until × or the next result, never 20 seconds (tests/test_plan_shows.py)
        self.assertNotIn("interval: 20000", panel)


if __name__ == "__main__":
    unittest.main()
