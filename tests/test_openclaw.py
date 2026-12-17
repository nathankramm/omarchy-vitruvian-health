"""OpenClaw counts as installed where Omarchy would launch it (round 33, F-7). Omarchy's omarchy-agent runs
omarchy-launch-openclaw, which sets OpenClaw up, when the openclaw package is present and its command isn't yet; Add a
document, Test it and Make a plan refused with "Openclaw isn't installed. Pick another agent." in that state. The check
now asks omarchy-pkg-present, as Omarchy does. Stand-in commands only."""

import os
import stat
import tempfile
import unittest
from unittest import mock

import helpers  # noqa: F401  (puts the engine on the path)
from standin_launcher import omarchy_opens
from vitruvian import launch


def no_agent(agent, package_answer):
    folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    stub = os.path.join(folder, "omarchy-pkg-present")
    with open(stub, "w", encoding="utf-8") as f:
        f.write(f"#!/bin/sh\nexit {package_answer}\n")
    os.chmod(stub, stat.S_IRWXU)
    with omarchy_opens():
        return launch.no_agent({"PATH": folder, "HOME": folder}, launch.Snapshot(agent))


class OpenClawTest(unittest.TestCase):
    def test_the_package_without_the_command(self):
        self.assertIsNone(no_agent("openclaw", 0))

    def test_neither_is_refused(self):
        got = no_agent("openclaw", 1)
        self.assertIn("isn't installed", got["error"])

    def test_another_agent_needs_its_command(self):
        # whatever this machine's login shell finds: Omarchy r8441 installs claude at /usr/bin (round 42, T2)
        with mock.patch.object(launch, "in_login_path", return_value=False):
            got = no_agent("claude", 0)
        self.assertIn("isn't installed", got["error"])


if __name__ == "__main__":
    unittest.main()
