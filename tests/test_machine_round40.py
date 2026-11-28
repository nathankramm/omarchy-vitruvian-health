"""Round 40's machine lows: after Units was switched the plan stayed in the old units with nothing saying so (F-3); and
Omarchy's local model showed as "Local", while the installed check passed for any bash builtin (F-4). Every record is
synthetic."""

import datetime as dt
import os
import tempfile
import unittest

import helpers
from test_seamless import sample
from vitruvian import agent, launch, views_plan


def agent_file(name):
    folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    path = os.path.join(folder, "agent")
    with open(path, "w", encoding="utf-8") as f:
        f.write(name + "\n")
    return path


class UnitsChangedTest(unittest.TestCase):
    def test_a_plan_in_the_other_units_says_so(self):
        home, today = sample(), dt.date.today().isoformat()
        metric = helpers.run(home, "--units", "metric", "card", today=today)[0]["plan"]
        self.assertEqual(metric["setup_changed"], views_plan.UNITS)
        self.assertEqual(metric["checked"], "")
        self.assertIn("your units as they are now", metric["not_checked"])
        self.assertIsNone(helpers.run(home, "--units", "us", "card", today=today)[0]["plan"]["setup_changed"])

    def test_the_plans_own_units(self):
        self.assertEqual(views_plan.written_units({"food": "Add 5 lb a week.", "sessions": []}), "us")
        self.assertEqual(views_plan.written_units({"food": "Add 2.5 kg a week.", "sessions": []}), "metric")
        self.assertIsNone(views_plan.written_units({"food": "Walk daily.", "sessions": []}))


class LocalModelTest(unittest.TestCase):
    def test_its_name_is_omarchys(self):
        self.assertEqual(agent.display_name("local"), "Local model")

    def test_a_builtin_is_no_agent_and_local_is_pis(self):
        bin_dir = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        env = {"HOME": os.environ["VITRUVIAN_HOME"], "PATH": bin_dir}
        for builtin in ("cd", "if"):
            with self.subTest(builtin=builtin):
                refused = launch.no_agent({**env, "VITRUVIAN_AGENT_FILE": agent_file(builtin)})
                self.assertIsNotNone(refused)
                self.assertIn("isn't installed", refused["error"])
        # the local model is found as Pi, which Omarchy opens it in (the login shell's PATH may hold Pi already)
        self.assertEqual(launch.HOSTED_IN["local"], "pi")
        pi = os.path.join(bin_dir, "pi")
        with open(pi, "w", encoding="utf-8") as f:
            f.write("#!/bin/sh\n")
        os.chmod(pi, 0o700)
        self.assertIsNone(launch.no_agent({**env, "VITRUVIAN_AGENT_FILE": agent_file("local")}))


if __name__ == "__main__":
    unittest.main()
