"""An agent is told to run the engine through bash, as the window runs it (round 35, F-4; round 33, F-5). The prompts
named bin/vitruvian to execute, which fails in a home mounted noexec or a copy that lost the script's exec bit: the
agent's proposal-check or plan-check never ran. An import Vitruvian starts itself runs the same way."""

import shlex
import unittest

import helpers
import test_apple_health as ah
from vitruvian import launch, verbs_coach

HOME = "/home/someone/.local/share/vitruvian"


class PromptTest(unittest.TestCase):
    def test_the_add_prompt(self):
        prompt = launch.add_prompt("/tmp/lab.pdf", HOME, "us", "01ABCDEFGHJKMNPQRSTVWXYZ00")
        self.assertIn(f"run `/usr/bin/bash {shlex.quote(launch.bin_path())} ", prompt)

    def test_the_plan_prompt(self):
        prompt = verbs_coach.plan_prompt(HOME, "us")
        self.assertIn(f"/usr/bin/bash {shlex.quote(launch.bin_path())} ", prompt)
        self.assertNotIn(f"`{shlex.quote(launch.bin_path())} ", prompt)


class ImportTest(unittest.TestCase):
    def test_an_import_starts_through_bash(self):
        home = helpers.new_home()
        helpers.write_index(home, [])
        out, code = helpers.run(home, "add", ah.make_zip([]))
        self.assertEqual(code, 0, out)
        self.assertEqual(out["command"][:2], ["/usr/bin/bash", launch.bin_path()], out)


if __name__ == "__main__":
    unittest.main()
