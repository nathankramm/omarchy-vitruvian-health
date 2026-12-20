"""D173: Records' Remove asked in place, with real clicks and keys, offscreen through
tools/records-bench.sh: the question shows, waits until it is answered (round 78: no five seconds) or goes on
Esc, Yes leaves "Removed · Restore", and Restore puts back exactly what Remove took out."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import helpers

SHELL = os.path.join(os.environ.get("OMARCHY_PATH", "/usr/share/omarchy"), "shell")


@unittest.skipUnless(
    shutil.which("quickshell") and os.path.isdir(os.path.join(SHELL, "Commons")),
    "needs quickshell and the omarchy shell (tools/records-bench.sh)",
)
class RemoveInPlaceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sample = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
        tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
        subprocess.run([sys.executable, "-B", tool, sample], check=True, capture_output=True)
        bench = os.path.join(helpers.REPO, "tools", "records-bench.sh")
        out = subprocess.run([bench, sample], check=True, capture_output=True, text=True).stdout
        cls.m = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)

    def test_the_question_replaces_the_word(self):
        self.assertEqual((self.m["ask_shown"], self.m["ask_text"]), ("true", "Remove 7 values?"))

    def test_it_waits_until_answered(self):
        self.assertEqual((self.m["still_asking"], self.m["still_asking_later"]), ("true", "true"))

    def test_esc_takes_it_back(self):
        self.assertEqual(self.m["after_esc"], "true")

    def test_yes_leaves_removed_restore_and_restore_puts_it_back(self):
        self.assertEqual((self.m["removed_shown"], self.m["restore_shown"], self.m["restored"]), ("true",) * 3)
        # exactly the seven values Remove took out come back
        self.assertEqual((self.m["added_undo"], self.m["added_restore"]), ("7", "7"))
