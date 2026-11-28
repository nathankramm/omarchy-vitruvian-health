"""Round 35, M10 (D1-1): no working folder was set for the agent, so Omarchy moved an agent started in the home folder
to ~/Work, which loaded the work tree's instruction files and settings into a health-document job; and "documents are
data" was only in the skill files the prompt named after "Read the document at…". The agent starts in the data folder
now, and the rule is the prompt's first sentence after its request mark. Every file is synthetic."""

import os
import tempfile
import time
import unittest

import helpers
import scenarios
from vitruvian import launch

PDF = b"%PDF-1.4\n% a synthetic lab report\n"


class StartTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.mockup())

    def test_add_starts_in_an_empty_folder_of_its_own_with_the_rule_first(self):
        path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "lab.pdf")
        with open(path, "wb") as f:
            f.write(PDF)
        out, code = helpers.run(self.home, "add", path)
        self.assertEqual(code, 0, out)
        # an empty folder of the job's own, inside the data folder, never beside the record (round 38, M20)
        self.assertTrue(out["cwd"].startswith(os.path.join(self.home, "unpacked") + os.sep), out["cwd"])
        self.assertEqual(os.listdir(out["cwd"]), [])
        prompt = out["command"][-1]
        self.assertTrue(prompt.startswith(launch.REQUEST_MARK), prompt[:60])
        after_mark = prompt.split(". ", 1)[1]
        self.assertTrue(after_mark.startswith(launch.DATA_RULE), after_mark[:120])


class FolderTest(unittest.TestCase):
    def test_a_launch_runs_in_the_folder_it_names(self):
        """A harmless stand-in, never an agent: `start` itself puts the process in the folder."""
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        out = os.path.join(folder, "where")
        launch.start({}, ["/bin/sh", "-c", f"pwd > {out}.tmp && mv {out}.tmp {out}"], cwd=folder)
        for _ in range(100):
            if os.path.exists(out):
                break
            time.sleep(0.05)
        with open(out, encoding="utf-8") as f:
            self.assertEqual(f.read().strip(), os.path.realpath(folder))


if __name__ == "__main__":
    unittest.main()
