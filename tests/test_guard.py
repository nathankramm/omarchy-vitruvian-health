"""The suite refuses to run unless VITRUVIAN_HOME is a temp folder (build rule 3), no test process reads or writes in
the person's own Downloads or Documents (round 56, item 20), and none starts Omarchy's own commands or the local
model's (round 75)."""

import os
import subprocess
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


class OmarchysOwnTest(unittest.TestCase):
    """Round 75's own test called the engine with an env that wasn't a dry run's, and it asked the real `omarchy models
    status` once. Each test process now stops a run of Omarchy's own commands, or the local model's, before it starts.
    The guard is tried on names nobody has: with it broken, the run fails on a missing file and starts nothing."""

    def missing(self, folder):
        return os.path.join(folder, "omarchy-no-such-" + uuid.uuid4().hex)

    def test_a_run_in_omarchys_own_folders_is_stopped_before_it_starts(self):
        for folder in helpers.OMARCHY_BINS:
            with self.subTest(folder=folder), self.assertRaises(helpers.OmarchyReached):
                subprocess.run([self.missing(folder), "models", "status", "--json"], check=False)

    def test_so_is_a_spawn_and_a_path_through_a_link(self):
        with self.assertRaises(helpers.OmarchyReached):
            os.posix_spawn(self.missing(helpers.OMARCHY_BINS[0]), ["omarchy"], {})
        link = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "bin")
        os.symlink(helpers.OMARCHY_BINS[0], link)
        with self.assertRaises(helpers.OmarchyReached):
            subprocess.run([self.missing(link)], check=False)

    def test_omarchy_found_on_the_path_is_its_own(self):
        """Found as exec finds it, without running it."""
        if not os.path.isfile(os.path.join(helpers.OMARCHY_BINS[0], "omarchy")):
            self.skipTest("no Omarchy here")
        self.assertTrue(helpers.real_program(helpers.program("omarchy", {"PATH": helpers.OMARCHY_BINS[0]})))

    def test_the_local_models_by_name_outside_the_suites_folders(self):
        self.assertTrue(helpers.real_program("/usr/bin/pi"))
        self.assertTrue(helpers.real_program("/usr/local/bin/omarchy-local-ai"))
        self.assertFalse(helpers.real_program(os.path.join(tempfile.gettempdir(), "standins", "pi")))
        self.assertFalse(helpers.real_program("/usr/bin/bash"))

    def test_a_stand_in_runs(self):
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        standin = os.path.join(folder, "omarchy")
        with open(standin, "w", encoding="utf-8") as f:
            f.write("#!/bin/sh\necho stand-in\n")
        os.chmod(standin, 0o755)
        done = subprocess.run([standin], capture_output=True, text=True, check=False)
        self.assertEqual(done.stdout, "stand-in\n")
        done = subprocess.run(["omarchy"], capture_output=True, text=True, env={"PATH": folder}, check=False)
        self.assertEqual(done.stdout, "stand-in\n")

    def test_the_engine_s_own_excepts_do_not_hide_it(self):
        self.assertFalse(issubclass(helpers.OmarchyReached, Exception))


if __name__ == "__main__":
    unittest.main()
