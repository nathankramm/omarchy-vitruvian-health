"""tools/parallel_tests.py, the suite as CI runs it (D446): every module discovery finds, each in its own process, the
counts read from unittest's own lines, and a failure, an import error or a module past its time never passing."""

import fnmatch
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

import helpers

TOOL = os.path.join(helpers.REPO, "tools", "parallel_tests.py")


def load():
    spec = importlib.util.spec_from_file_location("parallel_tests", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(*args):
    return subprocess.run([sys.executable, "-B", TOOL, *args], capture_output=True, text=True, timeout=600)


class ModulesTest(unittest.TestCase):
    def test_every_module_discovery_finds(self):
        """Discovery's own pattern, test*.py, in a folder that has no packages for it to search too."""
        names = load().modules()
        found = fnmatch.filter(os.listdir(os.path.join(helpers.REPO, "tests")), "test*.py")
        self.assertEqual(names, sorted(n[: -len(".py")] for n in found))
        self.assertIn("test_parallel_tests", names)
        for folder, _, files in os.walk(os.path.join(helpers.REPO, "tests")):
            self.assertNotIn("__init__.py", files, folder)

    def test_the_recorded_slowest_go_first_and_the_rest_by_the_median(self):
        tool = load()
        record = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "durations.json")
        with open(record, "w", encoding="utf-8") as f:
            json.dump({"test_a": 1.0, "test_b": 50.0, "test_c": 5.0}, f)
        tool.DURATIONS = record
        self.assertEqual(
            tool.slowest_first(["test_a", "test_c", "test_new", "test_b"]), ["test_b", "test_c", "test_new", "test_a"]
        )


class CountsTest(unittest.TestCase):
    def test_unittests_own_lines(self):
        counts = load().counts
        self.assertEqual(counts("...\nRan 5 tests in 0.1s\n\nOK (skipped=2)\n"), (5, 0, 0, 2))
        self.assertEqual(counts("Ran 1 test in 0.0s\n\nOK\n"), (1, 0, 0, 0))
        self.assertEqual(counts("Ran 9 tests in 2s\n\nFAILED (failures=1, errors=2, skipped=3)\n"), (9, 1, 2, 3))
        self.assertIsNone(counts("Traceback (most recent call last):\n"))


class RunTest(unittest.TestCase):
    def test_modules_that_pass(self):
        out = run("--jobs", "2", "test_issue_forms", "test_manifest_words")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertRegex(out.stdout, r"Ran \d+ tests in 2 modules, 2 at a time")
        self.assertTrue(out.stdout.rstrip().endswith("OK"))

    def test_a_module_that_cannot_import_fails(self):
        out = run("test_issue_forms", "test_no_such_module")
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("=== test_no_such_module", out.stdout)
        self.assertIn("FAILED: test_no_such_module", out.stdout)

    def test_a_module_past_its_time_is_stopped_and_fails(self):
        out = run("--timeout", "1", "test_sample")
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("test_sample was still running after 1 s and was stopped", out.stdout)


class EnginePythonTest(unittest.TestCase):
    """D450: bin/vitruvian runs on /usr/bin/python3 whatever runs the tests, so a suite on 3.12 here ran the engine on
    3.14. --engine-python gives every module a copy of the engine that runs on the Python named."""

    def logging_python(self):
        """A Python that notes each run in a log, then is sys.executable."""
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        log, python = os.path.join(folder, "ran.log"), os.path.join(folder, "python")
        with open(python, "w", encoding="utf-8") as f:
            f.write(f'#!/bin/sh\necho "$*" >> "{log}"\nexec "{sys.executable}" "$@"\n')
        os.chmod(python, 0o700)
        return python, log

    def test_the_copy_runs_on_the_python_named(self):
        python, log = self.logging_python()
        under = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        root = load().engine_on(python, under)
        env = dict(os.environ, VITRUVIAN_HOME=os.path.join(under, "none"))
        out = subprocess.run([os.path.join(root, "bin", "vitruvian"), "card"], capture_output=True, text=True, env=env)
        self.assertIs(json.loads(out.stdout).get("exists"), False, out.stderr)
        with open(log, encoding="utf-8") as f:
            self.assertIn("-I -B", f.read())
        for part in ("python", "data", "bin", "assets"):
            self.assertTrue(os.path.isdir(os.path.join(root, part)), part)

    def test_every_module_is_given_it(self):
        python, log = self.logging_python()
        out = run("--engine-python", python, "--jobs", "1", "test_folder_is_file")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertIn(f"the engine runs on {python}", out.stdout)
        with open(log, encoding="utf-8") as f:
            self.assertIn("-I -B", f.read())

    def test_a_python_that_is_no_program_is_refused(self):
        out = run("--engine-python", os.path.join(helpers.REPO, "no-such-python"), "test_issue_forms")
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("is not a program", out.stderr)


class WorkflowTest(unittest.TestCase):
    def test_ci_runs_it_with_room_and_a_short_tmpdir(self):
        """D446: one process outran CI's 20 minutes; the runner took 10 on 4 cores, so the limit leaves three times
        that. Under $RUNNER_TEMP (24 characters) every PDF print's socket path was too long until D451; TMPDIR is
        /tmp."""
        with open(os.path.join(helpers.REPO, ".github", "workflows", "ci.yml"), encoding="utf-8") as f:
            ci = f.read()
        job = ci.split("\n  python:\n", 1)[1].split("\n  mutants:\n", 1)[0]
        self.assertIn('python3 -B tools/parallel_tests.py --jobs "$(nproc)"', job)
        self.assertNotIn("unittest discover", job)
        tmpdir = re.search(r"export TMPDIR=(\S+) ", job).group(1)
        self.assertLessEqual(len(os.path.join(tmpdir, "v12345678")), 22, tmpdir)
        self.assertGreaterEqual(int(re.search(r"timeout-minutes: (\d+)", job).group(1)), 30)

    def test_ci_runs_the_oldest_python_and_the_newest(self):
        """D450: CI on 3.12 alone, and a check on this machine's 3.14 alone, each passed what the other failed. On the
        newest the engine runs on it too; on 3.12 it runs on Ubuntu's own /usr/bin/python3."""
        with open(os.path.join(helpers.REPO, ".github", "workflows", "ci.yml"), encoding="utf-8") as f:
            ci = f.read()
        job = ci.split("\n  python:\n", 1)[1].split("\n  mutants:\n", 1)[0]
        self.assertIn('python: ["3.12", "3.x"]', job)
        self.assertIn("python-version: ${{ matrix.python }}", job)
        self.assertIn('[[ "${{ matrix.python }}" == 3.12 ]] || engine=(--engine-python "$(command -v python3)")', job)
        self.assertIn('tools/parallel_tests.py --jobs "$(nproc)" "${engine[@]}"', job)


if __name__ == "__main__":
    unittest.main()
