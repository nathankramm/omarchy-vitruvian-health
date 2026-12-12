"""A killed export leaves no record behind (round 33, E-5). Save PDF writes the record's page into a scratch folder
under /tmp and removes it when the print ends; a print killed part way left the page there for good. The next export
now removes this user's own scratch folders that no print could still be using, by their name, never a link, and
leaves a fresh one alone. Every value is synthetic."""

import os
import shutil
import tempfile
import time
import unittest

import helpers
import scenarios
from vitruvian import verbs_export


def folder(base, name, age):
    path = os.path.join(base, name)
    os.makedirs(path)
    with open(os.path.join(path, "export.html"), "w", encoding="utf-8") as f:
        f.write("<p>Weight 80 kg</p>")
    then = time.time() - age
    os.utime(path, (then, then))
    return path


class LeftTest(unittest.TestCase):
    def test_an_old_scratch_folder_goes_and_the_rest_stay(self):
        base = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
        self.addCleanup(shutil.rmtree, base, True)
        old = folder(base, "vitruvian-export-old12345", verbs_export.LEFT_SECONDS + 60)
        fresh = folder(base, "vitruvian-export-new12345", 5)
        other = folder(base, "someone-elses-folder", verbs_export.LEFT_SECONDS + 60)
        link = os.path.join(base, "vitruvian-export-link1234")
        os.symlink(other, link)
        verbs_export.sweep_left(base)
        self.assertFalse(os.path.exists(old))
        for kept in (fresh, other, link):
            self.assertTrue(os.path.lexists(kept), kept)
        self.assertTrue(os.path.isfile(os.path.join(other, "export.html")))

    def test_each_export_sweeps_before_it_starts(self):
        """The sweep runs where an export makes its own scratch folder."""
        from unittest import mock

        base = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
        self.addCleanup(shutil.rmtree, base, True)
        old = folder(base, "vitruvian-export-old67890", verbs_export.LEFT_SECONDS + 60)
        with mock.patch.object(tempfile, "tempdir", base), mock.patch.object(verbs_export, "BROWSER_TMP_MAX", 4096):
            made = verbs_export._scratch()
        self.assertFalse(os.path.exists(old))
        self.assertTrue(os.path.isdir(made) and made.startswith(base), made)


class DeleteEverythingTest(unittest.TestCase):
    """Round 40, E-5: a print killed mid-run left the record as HTML in /tmp, and Delete everything left it there."""

    def test_its_own_folders_go_and_another_data_folders_stay(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        base = tempfile.gettempdir()
        own = folder(base, verbs_export.SCRATCH_PREFIX + verbs_export.folder_tag(home) + "abc", 5)
        other = folder(base, verbs_export.SCRATCH_PREFIX + verbs_export.folder_tag(home + "-other") + "abc", 5)
        # another data folder's scratch stays by design, and an engine that fails here leaves its own: the test takes
        # both away itself
        for made in (own, other):
            self.addCleanup(shutil.rmtree, made, True)
        out, code = helpers.run(home, "delete-all", "--confirm", "delete")
        self.assertEqual(code, 0, out)
        self.assertFalse(os.path.exists(own))
        self.assertTrue(os.path.exists(other))

    def test_a_card_read_takes_a_killed_prints_page(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        left = folder(tempfile.gettempdir(), "vitruvian-export-killed1", verbs_export.LEFT_SECONDS + 60)
        self.addCleanup(shutil.rmtree, left, True)
        helpers.run(home, "card")
        self.assertFalse(os.path.exists(left))


if __name__ == "__main__":
    unittest.main()
