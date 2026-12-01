"""Round 54: a bench copies the plugin and puts its own wrapper in the copy's bin/vitruvian. `cp -r` keeps a folder
that is a link as a link, so from a tree whose bin is one (a scratch tree linked to the repo) the wrapper was written
over the real bin/vitruvian, and every engine run after it went through a bench's wrapper (round 54's own mutant run,
for three hours). A bench's copy is the files themselves. The trees here are scratch copies; nothing is installed."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import helpers
from test_seamless import HAS_SHELL, NEEDS, sample

TOOLS = os.path.join(helpers.REPO, "tools")
PARTS = ("qml", "bin", "python", "data", "assets", "tools")


def copies_of_the_plugin():
    """(script, line) for each line of a tool that copies the plugin into a bench's own folder."""
    found = []
    for name in sorted(os.listdir(TOOLS)):
        if not name.endswith(".sh"):
            continue
        with open(os.path.join(TOOLS, name), encoding="utf-8") as f:
            found += [(name, line.strip()) for line in f if line.startswith("cp ") and "/cfg/plugin/" in line]
    return found


class EveryCopyTest(unittest.TestCase):
    def test_every_copy_of_the_plugin_follows_links(self):
        found = copies_of_the_plugin()
        self.assertGreaterEqual(len(found), 12, found)
        self.assertEqual([c for c in found if not c[1].startswith("cp -rL ")], [])


@unittest.skipUnless(HAS_SHELL, NEEDS)
class LinkedTreeTest(unittest.TestCase):
    def test_a_bench_from_a_linked_tree_leaves_the_real_files_alone(self):
        work = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        real, linked = os.path.join(work, "real"), os.path.join(work, "linked")
        os.makedirs(linked)
        for part in PARTS:
            shutil.copytree(os.path.join(helpers.REPO, part), os.path.join(real, part))
            os.symlink(os.path.join(real, part), os.path.join(linked, part))
        shutil.copytree(os.path.join(helpers.REPO, "tests", "fixtures"), os.path.join(real, "tests", "fixtures"))
        os.symlink(os.path.join(real, "tests"), os.path.join(linked, "tests"))
        engine = os.path.join(real, "bin", "vitruvian")
        with open(engine, encoding="utf-8") as f:
            before = f.read()
        journey = os.path.join(work, "journey.js")
        with open(journey, "w", encoding="utf-8") as f:
            f.write('        function () { rig.say("up", "yes"); },\n')
        bench = os.path.join(linked, "tools", "journey-bench.sh")
        done = subprocess.run([bench, sample(), "body", journey], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr[-800:])
        self.assertIn("up=yes", done.stdout)
        with open(engine, encoding="utf-8") as f:
            self.assertEqual(f.read(), before, "the bench wrote its wrapper over the tree's own bin/vitruvian")
        self.assertEqual(os.listdir(os.path.join(real, "bin")), ["vitruvian"])


if __name__ == "__main__":
    sys.exit(unittest.main())
