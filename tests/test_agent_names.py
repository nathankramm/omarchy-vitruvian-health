"""Round 35, F-7 (= R30-F-4): an agent set by a raw command was named by it whole, its path and flags included
("Aider --model x is reading lab.pdf"). The name is the command's own, capitalized; the known ones by the map."""

import os
import re
import unittest

import helpers  # noqa: F401  (the guard and the engine's path)
from vitruvian import agent


class NameTest(unittest.TestCase):
    def test_the_commands_own_name(self):
        for command, name in (
            ("claude", "Claude"),
            ("codex --full-auto", "Codex"),
            ("aider --model sonnet", "Aider"),
            ("/usr/local/bin/freebuff", "Freebuff"),
            ("dsh", "DeepSeek Harness"),
            ("", ""),
        ):
            with self.subTest(command=command):
                self.assertEqual(agent.display_name(command), name)

    def test_each_harness_by_omarchys_own_name(self):
        """Round 38, F-4: "Agy", "Cursor-agent". Omarchy's script names each one; Claude stays Claude, as the README
        and the window say it."""
        script = os.path.join(os.environ.get("OMARCHY_PATH", "/usr/share/omarchy"), "bin", "omarchy-default-agent")
        if not os.path.isfile(script):
            self.skipTest("no omarchy-default-agent here")
        with open(script, encoding="utf-8") as f:
            named = dict(re.findall(r'agent="([\w-]+)"; name="([^"]+)"', f.read()))
        for command, name in agent.DISPLAY_NAMES.items():
            if command in named and command != "claude":
                with self.subTest(command=command):
                    self.assertEqual(name, named[command])
        self.assertGreater(len(set(named) & set(agent.DISPLAY_NAMES)), 10)


if __name__ == "__main__":
    unittest.main()
