"""After the functional test (2026-10-31, D112–D116): every job waits for its own result,
the window holds at half width, and finished Add and Test it agents say the terminal can close."""

import json
import os
import re
import time
import unittest

import helpers
import scenarios
import test_add
import test_coach

DONE = "Done. You can close this terminal."


def waiting(home):
    return helpers.run(home, "card")[0]["waiting"]


def qml(name):
    with open(os.path.join(helpers.REPO, "qml", name), encoding="utf-8") as f:
        return f.read()


class WaitingTest(unittest.TestCase):
    """The card says which jobs still wait; the bar's face shows only one state, so it cannot."""

    def test_nothing_waits(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        self.assertEqual(waiting(home), {"agent_test": False, "add": False, "import": False, "coach": False})

    def test_add_waits_for_its_proposal(self):
        home, rid = test_add.start_add()
        self.assertTrue(waiting(home)["add"])
        held = [test_add.row(7, "ldl_c", "LDL", "2.7", "mg/dL")]
        test_add.write_proposal(home, rid, test_add.LIPIDS + held)
        later = time.time() + 2
        os.utime(os.path.join(home, "proposal.json"), (later, later))
        # D168: the proposal is written; the agent's own check has not passed yet
        self.assertTrue(waiting(home)["add"])
        test_add.check(home)
        self.assertFalse(waiting(home)["add"])

    def test_a_proposal_saved_in_full_stops_waiting(self):
        home, rid = test_add.start_add()
        test_add.write_proposal(home, rid, test_add.LIPIDS)
        test_add.check(home)
        self.assertFalse(os.path.exists(os.path.join(home, "proposal.json")))
        self.assertFalse(waiting(home)["add"])

    def test_an_old_add_stops_waiting(self):
        home, _ = test_add.start_add()
        old = time.time() - 11 * 60
        os.utime(os.path.join(home, "request.json"), (old, old))
        self.assertFalse(waiting(home)["add"])

    def test_coach_waits_for_its_plan(self):
        home = test_coach.coach_home()
        test_coach.run_coach(home)
        w = waiting(home)
        self.assertTrue(w["coach"])
        self.assertFalse(w["add"], "a coach request is not an Add")

    def test_the_agent_test_waits_for_its_file(self):
        home = test_coach.coach_home()
        helpers.run(home, "agent-test")
        self.assertTrue(waiting(home)["agent_test"])
        with open(os.path.join(home, "agent-test.json"), "w") as f:
            json.dump({"ok": True}, f)
        self.assertFalse(waiting(home)["agent_test"])

    def test_an_old_import_is_not_a_job(self):
        """D112: the status.json a finished import leaves never ends or starts a wait."""
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        with open(os.path.join(home, "status.json"), "w") as f:
            json.dump({"state": "done", "message": "Imported 120 new values", "progress": 1}, f)
        self.assertFalse(waiting(home)["import"])


class DoneLineTest(unittest.TestCase):
    """D116: Add and Test it end with one line; Coach stays for questions."""

    def test_add_and_test_it_end_with_the_line(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, code = helpers.run(home, "add", test_add.LAB)
        self.assertEqual(code, 0, out)
        self.assertTrue(out["command"][5].endswith(f'print exactly "{DONE}" and stop.'), out["command"][5])
        out, _ = helpers.run(test_coach.coach_home(), "agent-test")
        self.assertIn(DONE, out["command"][5])
        with open(
            os.path.join(helpers.REPO, "agents", "skills", "vitruvian-intake", "SKILL.md"), encoding="utf-8"
        ) as f:
            self.assertIn(DONE, f.read())

    def test_coach_stays_open(self):
        out, _ = test_coach.run_coach(test_coach.coach_home())
        self.assertNotIn(DONE, out["command"][5])
        # D163: the user may reply in the terminal; the agent rewrites through plan-check
        self.assertIn("I may reply with anything the plan should know", out["command"][5])
        self.assertIn("run plan-check again until it passes", out["command"][5])


class WindowQmlTest(unittest.TestCase):
    """The QML side, read as text (no live shell in tests)."""

    def test_a_job_refreshes_at_its_files_and_every_30_s_on_its_own_result(self):
        engine = qml("Engine.qml")
        # round 37, R27-F13: no more 2 s reads (tests/test_job_watch.py); round 23: a terminal closed late still ends
        # its wait (tests/test_plan_shows.py's ClosedLateTest)
        self.assertNotIn("fastFor", engine)
        self.assertIn("property int slowEvery: 30 * 1000", engine)
        self.assertNotIn("root.waitSince = -1", engine)
        self.assertIn("root.card.waiting[root.job] === false", engine)
        # the handler reads the new card, not a binding on it (live, 2026-10-31)
        self.assertIn("!root.anyWaiting(root.card)", engine)
        self.assertNotIn("cardWaiting", engine)
        # watches end with their folder; they are made again when it exists again
        self.assertIn('model: root.folder !== "" && root.folderExists ?', engine)
        for name in ("request.json", "agent-test.json", "status.json", "index.jsonl", "plan-check.json"):
            self.assertIn(f'"{name}"', engine)
        panel = qml("Panel.qml")
        for gone in ("jobRunning", "checkJob", "jobTimeout", "polling"):
            self.assertNotIn(gone, panel)
        self.assertNotIn("polling", qml("BarWidget.qml"))
        # jobDone fires before bindings on the engine's card update (seen live 2026-10-31)
        self.assertIn("const card = engine.card;", panel)

    def test_the_header_wraps_at_half_width(self):
        panel = qml("Panel.qml")
        self.assertRegex(panel, r"readonly property bool oneRow: width >= Zoom\.px\(parent, Style\.space\(\d+\)\)")
        self.assertIn("id: headerFlow", panel)

    def test_review_rows_wrap_instead_of_cutting(self):
        review = qml(os.path.join("views", "Review.qml"))
        self.assertTrue(re.search(r"Flow \{\s+id: cells", review))


if __name__ == "__main__":
    unittest.main()
