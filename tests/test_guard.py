"""The suite refuses to run unless VITRUVIAN_HOME is a temp folder (build rule 3), and no test process reads or
writes in the person's own Downloads or Documents (round 56, item 20)."""

import os
import tempfile
import unittest
import uuid

import helpers

THEIRS = os.path.join(helpers.ACCOUNT_HOME, "Downloads")


class GuardTest(unittest.TestCase):
    def test_this_run_is_guarded(self):
        self.assertIsNone(helpers.guard_problem(os.environ))

    def test_unset_fails(self):
        env = {"PYTHONDONTWRITEBYTECODE": "1"}
        self.assertIn("unset", helpers.guard_problem(env))

    def test_real_folder_fails(self):
        env = {"VITRUVIAN_HOME": helpers.REAL_DATA, "PYTHONDONTWRITEBYTECODE": "1"}
        self.assertIn("real data folder", helpers.guard_problem(env))

    def test_home_folder_fails(self):
        env = {"VITRUVIAN_HOME": os.path.expanduser("~/vitruvian-test"), "PYTHONDONTWRITEBYTECODE": "1"}
        self.assertIn("not inside a temporary folder", helpers.guard_problem(env))

    def test_tmp_prefix_is_not_enough(self):
        env = {"VITRUVIAN_HOME": "/tmpx/vitruvian", "PYTHONDONTWRITEBYTECODE": "1"}
        self.assertIn("not inside a temporary folder", helpers.guard_problem(env))

    def test_bytecode_must_be_off(self):
        env = {"VITRUVIAN_HOME": "/tmp/v"}
        self.assertIn("PYTHONDONTWRITEBYTECODE", helpers.guard_problem(env))

    def test_temp_folder_passes(self):
        env = {"VITRUVIAN_HOME": "/tmp/v/case", "PYTHONDONTWRITEBYTECODE": "1"}
        self.assertIsNone(helpers.guard_problem(env))

    def test_engine_never_resolves_the_real_folder_in_tests(self):
        from vitruvian import store

        self.assertNotEqual(store.resolve_home(os.environ), helpers.REAL_DATA)


class PersonsFoldersTest(unittest.TestCase):
    """Rounds 54 and 55 listed names from the real ~/Downloads. Each test process now stops a read or a write there
    before it happens, and the test that tried errors. The guard is tried on a folder inside the real Downloads that
    nobody has: with the guard broken, the read fails on a missing folder and lists nothing."""

    def nowhere(self):
        return os.path.join(THEIRS, "no-such-folder-" + uuid.uuid4().hex)

    def test_a_listing_is_stopped_before_it_happens(self):
        with self.assertRaises(helpers.PersonsFolderReached):
            os.listdir(self.nowhere())
        with self.assertRaises(helpers.PersonsFolderReached):
            os.scandir(self.nowhere())

    def test_an_open_for_reading_or_writing_is_stopped(self):
        for mode in ("r", "w"):
            with self.subTest(mode=mode), self.assertRaises(helpers.PersonsFolderReached):
                open(os.path.join(self.nowhere(), "file.txt"), mode)

    def test_so_is_documents_and_a_path_through_a_link(self):
        with self.assertRaises(helpers.PersonsFolderReached):
            os.listdir(os.path.join(helpers.ACCOUNT_HOME, "Documents", "no-such-folder-" + uuid.uuid4().hex))
        link = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "dl")
        os.symlink(THEIRS, link)
        with self.assertRaises(helpers.PersonsFolderReached):
            os.listdir(os.path.join(link, "no-such-folder-" + uuid.uuid4().hex))

    def test_the_engine_s_own_excepts_do_not_hide_it(self):
        self.assertFalse(issubclass(helpers.PersonsFolderReached, Exception))

    def test_everything_else_is_untouched(self):
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        with open(os.path.join(folder, "Downloads.txt"), "w", encoding="utf-8") as f:
            f.write("synthetic")
        self.assertEqual(os.listdir(folder), ["Downloads.txt"])
        self.assertFalse(helpers.persons_folder(THEIRS + "-not"))
        self.assertTrue(helpers.persons_folder(THEIRS))


if __name__ == "__main__":
    unittest.main()
