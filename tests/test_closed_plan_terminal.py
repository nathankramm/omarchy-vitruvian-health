"""Round 38, B-3: a plan whose terminal closed held Back up, Restore and Delete everything for two hours, with "Your
agent is still working in its terminal" while the card showed nothing running. Every record is synthetic."""

import json
import os
import time
import unittest

import helpers
from test_backup import a_record, backed_up
from vitruvian import backup, cli, jobs
from vitruvian.store import Store


def _request(home, watch, minutes_ago, kind="coach"):
    path = os.path.join(home, "request.json")
    with open(path, "w") as f:
        json.dump({"kind": kind, "request_id": "01R38B3NOPROCESSCARRIESTHIS", "watch": watch}, f)
    then = time.time() - minutes_ago * 60
    os.utime(path, (then, then))


class ClosedPlanTerminalTest(unittest.TestCase):
    def test_a_closed_terminal_holds_nothing(self):
        home = a_record()
        path = backed_up(home)
        _request(home, watch=True, minutes_ago=90)
        card, _ = helpers.run(home, "card")
        self.assertFalse(card["waiting"]["coach"])
        got, code = helpers.run(home, "backup", check=False)
        self.assertEqual(code, 0, got)
        got, code = helpers.run(home, "restore-backup", path, "--confirm", "restore", check=False)
        self.assertEqual(code, 0, got)
        got, code = helpers.run(home, "delete-all", "--confirm", "delete", check=False)
        self.assertEqual(code, 0, got)

    def test_a_plan_it_cant_watch_names_the_way_out(self):
        home = a_record()
        _request(home, watch=False, minutes_ago=90)
        for args in (("backup",), ("delete-all", "--confirm", "delete")):
            got, code = helpers.run(home, *args, check=False)
            self.assertNotEqual(code, 0, got)
            self.assertIn("Stop waiting for this plan", got["error"])
            self.assertNotIn("still working in its terminal", got["error"])
        got, code = helpers.run(home, "add-text", "BP 128/82", check=False)
        self.assertNotEqual(code, 0, got)
        self.assertIn("Stop waiting for this plan", got["error"])

    def test_an_open_terminal_says_so_and_how_to_end_it(self):
        home = a_record()
        _request(home, watch=True, minutes_ago=0)
        got, code = helpers.run(home, "backup", check=False)
        self.assertNotEqual(code, 0, got)
        self.assertEqual(got["error"], jobs.PLAN_WATCHED.format(act="Back up"))
        self.assertEqual(
            backup.held_by(Store(home), backup.BUSY, "Restore the backup"),
            jobs.PLAN_WATCHED.format(act="Restore the backup"),
        )
        got, code = helpers.run(home, "delete-all", "--confirm", "delete", check=False)
        self.assertEqual(got["error"], jobs.PLAN_WATCHED.format(act="Delete everything"))

    def test_an_add_it_cant_watch_names_stop_waiting(self):
        home = a_record()
        _request(home, watch=False, minutes_ago=1, kind="add")
        got, code = helpers.run(home, "backup", check=False)
        self.assertNotEqual(code, 0, got)
        self.assertEqual(got["error"], jobs.ADD_UNWATCHED.format(act="Back up"))
        self.assertNotEqual(cli.AGENT_RUNNING, got["error"])


if __name__ == "__main__":
    unittest.main()
