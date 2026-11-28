"""The agent watch (round 26, item 7, D244; review #25): "the agent's run is gone" is trusted only for an agent checked
to carry the request's id on its command line for as long as its window is open. Any other keeps the timed wait."""

import json
import os
import tempfile
import time
import unittest

import helpers
import scenarios
from vitruvian import launch


def agent_file(name):
    path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "agent")
    with open(path, "w", encoding="utf-8") as f:
        f.write(name + "\n")
    return path


class WatchTest(unittest.TestCase):
    def test_only_claude_code_is_checked(self):
        self.assertEqual(launch.WATCHED, ("claude",))

    def test_an_unchecked_agent_keeps_the_timed_wait(self):
        """OpenClaw goes through a launcher, and an agent may rename its process: a minute with no id is no signal."""
        for name in ("openclaw", "codex", "gemini", "opencode", "freebuff"):
            with self.subTest(agent=name):
                home = helpers.new_home()
                helpers.write_index(home, scenarios.mockup())
                doc = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "lab.pdf")
                with open(doc, "wb") as f:
                    f.write(b"%PDF-1.4\n")
                env = {"VITRUVIAN_AGENT_FILE": agent_file(name)}
                helpers.run(home, "add", doc, env=env)
                with open(os.path.join(home, "request.json"), encoding="utf-8") as f:
                    self.assertFalse(json.load(f)["watch"])
                then = time.time() - 5 * 60
                os.utime(os.path.join(home, "request.json"), (then, then))
                card, _ = helpers.run(home, "card", env=env)
                self.assertTrue(card["waiting"]["add"], card["waiting"])

    def test_claude_code_is_watched(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        doc = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "lab.pdf")
        with open(doc, "wb") as f:
            f.write(b"%PDF-1.4\n")
        helpers.run(home, "add", doc, env={"VITRUVIAN_AGENT_FILE": agent_file("claude --model opus")})
        with open(os.path.join(home, "request.json"), encoding="utf-8") as f:
            self.assertTrue(json.load(f)["watch"])


if __name__ == "__main__":
    unittest.main()
