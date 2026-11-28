"""R27-F1: "Agent isn't installed" was judged from the bar's own PATH, while the launch runs a login shell: a command
installed under a folder the login shell adds (~/.local/bin, a version manager's shims) read as missing. The check asks
the login shell too, the command passed as data. Every file is synthetic; nothing is launched."""

import os
import stat
import tempfile
import unittest

import helpers  # noqa: F401  (the guard and the engine's path)
from vitruvian import launch


def home_with(agent_name, profile_adds):
    home = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    os.makedirs(os.path.join(home, "bin"))
    tool = os.path.join(home, "bin", agent_name)
    with open(tool, "w", encoding="utf-8") as f:
        f.write("#!/bin/sh\nexit 0\n")
    os.chmod(tool, stat.S_IRWXU)
    with open(os.path.join(home, ".bash_profile"), "w", encoding="utf-8") as f:
        f.write('export PATH="$HOME/bin:$PATH"\n' if profile_adds else "")
    agent_file = os.path.join(home, "agent")
    with open(agent_file, "w", encoding="utf-8") as f:
        f.write(agent_name + "\n")
    return {"HOME": home, "PATH": "/usr/bin:/bin", "VITRUVIAN_AGENT_FILE": agent_file}


class LoginPathTest(unittest.TestCase):
    def test_an_agent_the_login_shell_finds_is_installed(self):
        self.assertIsNone(launch.no_agent(home_with("myagent", True)))

    def test_one_nowhere_is_still_missing(self):
        out = launch.no_agent(home_with("myagent", False))
        self.assertIn("isn't installed", out["error"])

    def test_a_command_is_data(self):
        self.assertFalse(launch.in_login_path({"PATH": "/usr/bin:/bin"}, "x; touch /tmp/never"))


if __name__ == "__main__":
    unittest.main()
