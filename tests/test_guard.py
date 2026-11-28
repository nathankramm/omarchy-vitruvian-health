"""The suite refuses to run unless VITRUVIAN_HOME is a temp folder (build rule 3)."""

import os
import unittest

import helpers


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


if __name__ == "__main__":
    unittest.main()
