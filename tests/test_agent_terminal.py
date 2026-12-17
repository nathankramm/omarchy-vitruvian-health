"""The agent's terminal keeps the user's umask, and Rewrite's reasons stay off its command line (round 28, review F15,
E8). Every file is synthetic."""

import os
import tempfile
import unittest
import zipfile

import helpers
import scenarios
from test_coach import check, coach_home, read, run_coach, valid_plan
from vitruvian import launch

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


class AgentTerminalTest(unittest.TestCase):
    def test_the_terminal_keeps_the_users_umask(self):
        self.assertNotIn("umask", " ".join(launch.agent_command(launch.Snapshot("claude"), "x")))

    def test_rewrites_reasons_stay_off_the_command_line(self):
        h = coach_home()
        run_coach(h)
        b = read(h, "plan-brief.json")
        out, code = check(h, valid_plan(b, habits=["Take creatine every morning"]))
        self.assertEqual(code, 1, out)
        os.remove(os.path.join(h, "request.json"))
        out, code = helpers.run(h, "coach")
        self.assertEqual(code, 0, out)
        prompt = out["command"][-1]
        self.assertNotIn("creatine", prompt)
        self.assertIn("last_reasons", prompt)
        self.assertTrue(read(h, "request.json")["last_reasons"])


if __name__ == "__main__":
    unittest.main()
