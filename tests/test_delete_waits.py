"""Delete everything waits for an agent at work and leaves other programs' temp files (round 28, review B7, B8). Every
file is synthetic."""

import os
import tempfile
import unittest
import zipfile

import helpers
import scenarios
from vitruvian import cli, jobs

PDF = b"%PDF-1.4\n% a synthetic lab report\n"


def folder():
    return tempfile.mkdtemp(prefix="lows-", dir=os.environ["VITRUVIAN_HOME"])


def home():
    h = helpers.new_home()
    helpers.write_index(h, scenarios.mockup())
    return h


def zipped(members, method=zipfile.ZIP_DEFLATED):
    path = os.path.join(folder(), "labs.zip")
    with zipfile.ZipFile(path, "w", method) as z:
        for name, data in members.items():
            z.writestr(name, data)
    return path


class DeleteEverythingTest(unittest.TestCase):
    def test_it_waits_for_an_agent_reading(self):
        h = home()
        helpers.run(h, "add-text", "LDL 104 mg/dL from my lab")
        out, code = helpers.run(h, "delete-all", "--confirm", "delete", check=False)
        self.assertEqual(code, 1, out)
        self.assertEqual(out["error"], jobs.ADD_WATCHED.format(act="Delete everything"))
        self.assertTrue(os.path.exists(os.path.join(h, "index.jsonl")))

    def test_it_waits_while_the_plan_agent_stays_open(self):
        """Round 33, E-6: once its plan passes, a plan's agent stays in its terminal, and a reply there writes into
        the folder: Delete everything waits for that terminal too, and runs once it is closed."""
        import json
        import time

        from test_run_gone import StandIn
        from vitruvian import runs

        h = home()
        with open(os.path.join(h, "request.json"), "w", encoding="utf-8") as f:
            json.dump({"kind": "coach", "request_id": "R34E6STANDIN0000000000000"}, f)
        with open(os.path.join(h, "plan-check.json"), "w", encoding="utf-8") as f:
            json.dump({"ok": True}, f)
        agent = StandIn(self, "Vitruvian request R34E6STANDIN0000000000000")
        out, code = helpers.run(h, "delete-all", "--confirm", "delete", check=False)
        self.assertEqual(code, 1, out)
        self.assertEqual(out["error"], cli.AGENT_RUNNING)
        self.assertTrue(os.path.exists(os.path.join(h, "index.jsonl")))
        agent.stop()
        # a killed process can stand in the process table a moment longer
        for _ in range(200):
            if not runs.carried("R34E6STANDIN0000000000000"):
                break
            time.sleep(0.01)
        out, code = helpers.run(h, "delete-all", "--confirm", "delete")
        self.assertEqual(code, 0, out)

    def test_another_programs_temp_file_stays(self):
        h = home()
        mine = os.path.join(h, "notes.tmp-backup")
        with open(mine, "w", encoding="utf-8") as f:
            f.write("not Vitruvian's")
        own = os.path.join(h, "index.jsonl.tmp-123-0a1b2c3d")
        with open(own, "w", encoding="utf-8") as f:
            f.write("{}")
        helpers.run(h, "delete-all", "--confirm", "delete")
        self.assertTrue(os.path.exists(mine))
        self.assertFalse(os.path.exists(own))


if __name__ == "__main__":
    unittest.main()
