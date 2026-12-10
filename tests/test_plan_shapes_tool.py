"""tools/plan_shapes.py's OUT (round 61, R61-3, D483): the tool makes it new. A folder, a file or a link already there,
and what the link points to, is left byte for byte, and the tool stops and names it; it used to delete OUT whole."""

import os
import subprocess
import sys
import tempfile
import unittest

import helpers
from test_golden_scratch import folder_of_files, snapshot

TOOL = os.path.join(helpers.REPO, "tools", "plan_shapes.py")


class OutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        cls.data = os.path.join(cls.root, "sample")
        tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
        subprocess.run([sys.executable, "-B", tool, cls.data], check=True, capture_output=True)

    def shape(self, out):
        argv = [sys.executable, "-I", "-B", TOOL, self.data, out, "3", "4", "short"]
        return subprocess.run(argv, capture_output=True, text=True, timeout=120)

    def assert_left(self, out, done):
        self.assertNotEqual(done.returncode, 0, done.stdout)
        self.assertIn(f"plan_shapes: {out} is already there and is left as it is", done.stderr)

    def test_a_folder_of_other_files_is_left(self):
        out = folder_of_files(tempfile.mkdtemp(dir=self.root))
        before = snapshot(out)
        done = self.shape(out)
        self.assertEqual(snapshot(out), before)
        self.assert_left(out, done)

    def test_a_link_and_what_it_points_to_are_left(self):
        root = tempfile.mkdtemp(dir=self.root)
        target = folder_of_files(root)
        link = os.path.join(root, "link")
        os.symlink(target, link)
        before = snapshot(target)
        done = self.shape(link)
        self.assertEqual(os.readlink(link), target)
        self.assertEqual(snapshot(target), before)
        self.assert_left(link, done)

    def test_a_new_folder_is_made_with_the_shaped_plan(self):
        out = os.path.join(tempfile.mkdtemp(dir=self.root), "shaped")
        done = self.shape(out)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(any(name.endswith(".json") for name in os.listdir(os.path.join(out, "plans"))))


if __name__ == "__main__":
    unittest.main()
