"""tools/parallel_tests.py, the suite as CI runs it (D446): every module discovery finds, each in its own process, the
counts read from unittest's own lines, and a failure, an import error or a module past its time never passing."""

import contextlib
import fnmatch
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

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


def with_record(tool, record):
    """`tool` reading `record` as tests/durations.json."""
    path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "durations.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(record, f)
    tool.DURATIONS = path
    return tool


class ShardsTest(unittest.TestCase):
    """D456: CI splits each Python's suite between runners; every module runs in exactly one shard."""

    def test_each_module_joins_the_lightest_shard_slowest_first(self):
        tool = with_record(load(), {"test_a": 10.0, "test_b": 9.0, "test_c": 8.0, "test_d": 1.0})
        self.assertEqual(
            tool.shards(["test_d", "test_c", "test_b", "test_a"], 2), [["test_a", "test_d"], ["test_b", "test_c"]]
        )
        self.assertEqual(tool.shards(["test_a"], 3), [["test_a"], [], []])

    def test_every_module_of_the_suite_in_exactly_one_shard_alike_each_time(self):
        tool = load()
        names = tool.modules()
        for count in (1, 2, 3, 5):
            split = tool.shards(names, count)
            self.assertEqual(len(split), count)
            self.assertEqual(sorted(n for shard in split for n in shard), names)
            self.assertEqual(split, load().shards(list(reversed(names)), count))

    def test_the_makespan_of_slots_filled_slowest_first(self):
        makespan = load().makespan
        self.assertEqual(makespan([3, 5, 3, 4], 2), 8)
        self.assertEqual(makespan([3, 5, 3, 4], 4), 5)
        self.assertEqual(makespan([], 4), 0)

    def test_a_shard_lists_its_modules_and_k_of_n_is_checked(self):
        out = run("--shard", "2/3", "--list")
        self.assertEqual(out.returncode, 0, out.stderr)
        listed = out.stdout.split("\n", 1)[1].split()
        self.assertTrue(out.stdout.startswith(f"parallel_tests: shard 2/3, {len(listed)} modules\n"), out.stdout)
        self.assertEqual(listed, load().slowest_first(load().shards(load().modules(), 3)[1]))
        for wrong in ("0/3", "4/3", "3", "a/b"):
            with self.subTest(wrong):
                out = run("--shard", wrong, "--list")
                self.assertEqual(out.returncode, 2, out.stdout)
                self.assertIn("K/N with 1 <= K <= N", out.stderr)
        self.assertEqual(run("--shard", "1/3", "test_sample").returncode, 2)

    def test_a_run_with_the_shell_orders_by_its_own_record(self):
        """D462: CI's record has a journey at the second it takes to skip with no shell; check.sh's run with the shell
        orders by a record of its own, so its slowest journeys start first."""
        record = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "durations-shell.json")
        with open(record, "w", encoding="utf-8") as f:
            json.dump({"test_sample": 1.0, "test_issue_forms": 900.0}, f)
        out = run("--durations", record, "--list", "test_sample", "test_issue_forms")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout.split(), ["test_issue_forms", "test_sample"])
        for other in (["--shard", "1/3"], ["--ci-budget"]):
            with self.subTest(other=other):
                self.assertEqual(run("--durations", record, *other, "--list").returncode, 2)

    def test_the_shell_record_starts_the_slowest_journey_first(self):
        """A module the record names and this tree lacks (the public tree leaves four out) changes nothing."""
        tool = load()
        tool.DURATIONS = os.path.join(helpers.REPO, "tests", "durations-shell.json")
        known, _ = tool.recorded()
        names = tool.modules()
        self.assertEqual(tool.slowest_first(names)[0], max((n for n in names if n in known), key=known.get))
        self.assertGreater(known["test_plan_layouts"], known["test_sample"])

    def test_a_record_of_one_shard_keeps_the_others(self):
        tool = with_record(load(), {"test_sample": 4.0, "test_issue_forms": 2.0, "test_gone_long_ago": 1.0})
        tool.record([("test_issue_forms", 3.04, 0, "")])
        with open(tool.DURATIONS, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"test_issue_forms": 3.0, "test_sample": 4.0})


class BudgetTest(unittest.TestCase):
    """D456: GitHub ran the whole suite in up to 32 of its 45 minutes, 2.3 times a 4-CPU rehearsal. Each shard of CI's
    job, projected onto GitHub's runner, must end in half its timeout."""

    def test_the_recorded_times_project_every_shard_in_half_the_timeout(self):
        tool = load()
        known, typical = tool.recorded()
        timeout, count = tool.ci_job()
        self.assertGreater(count, 1)
        for k, names in enumerate(tool.shards(tool.modules(), count), 1):
            projected = tool.makespan([known.get(n, typical) for n in names], tool.GITHUB_CPUS) * tool.GITHUB_SLOWDOWN
            self.assertLessEqual(projected, timeout * 60 / 2, f"shard {k}/{count}")

    def test_the_guard_holds_each_shard_to_1200_seconds(self):
        """Round 80b: a shard projected at 1,343 s passed a budget of 1,350."""
        timeout, _ = load().ci_job()
        self.assertLessEqual(timeout * 60 / 2, 1200)

    def test_the_record_names_the_suite(self):
        """Round 80b: 139 of 570 modules had no recorded time, so each counted as the median, 4 s, and one shard
        projected at 1,343 s beside another's 929. Past one module in twenty, record a 4-CPU run anew (--record)."""
        tool = load()
        known, _ = tool.recorded()
        names = tool.modules()
        missing = [n for n in names if n not in known]
        self.assertLessEqual(len(missing), len(names) / 20, missing)

    def test_a_run_projected_past_half_the_timeout_fails(self):
        tool = load()
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        tool.CI = os.path.join(folder, "ci.yml")
        tool.modules = lambda: ["test_a", "test_b", "test_c"]
        tool = with_record(tool, {"test_a": 3.0, "test_b": 2.0, "test_c": 1.0})
        job = '  python:\n    timeout-minutes: {t}\n    run: x --shard "${{{{ matrix.shard }}}}/2"\n\n  other:\n'
        results = [("test_a", 300.0, 0, ""), ("test_b", 200.0, 0, ""), ("test_c", 100.0, 0, "")]
        for minutes, fits in ((24, True), (22, False)):
            with self.subTest(minutes):
                with open(tool.CI, "w", encoding="utf-8") as f:
                    f.write("jobs:\n" + job.format(t=minutes))
                # shard 1 holds test_a, 300 s: 690 s on GitHub, against 720 s of 24 minutes and 660 s of 22
                self.assertEqual(tool.ci_job(), (minutes, 2))
                with contextlib.redirect_stdout(io.StringIO()) as said:
                    self.assertIs(tool.ci_budget(results), fits)
                self.assertIn("shard 1/2: 690 s of a", said.getvalue())
                self.assertEqual("PAST HALF THE TIMEOUT" in said.getvalue(), not fits)
        with contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertIs(tool.ci_budget(results[1:]), False)
        self.assertIn("this run has no time for test_a", said.getvalue())
        # a run the kernel kept off the four fast CPUs measured others: its projection is shown, never held to
        with mock.patch.dict(os.environ, {"VITRUVIAN_UNPINNED": "0-3"}):
            with contextlib.redirect_stdout(io.StringIO()) as said:
                self.assertIs(tool.ci_budget(results), True)
        self.assertIn("PAST HALF THE TIMEOUT", said.getvalue())
        self.assertIn("CI budget: not judged, this run was refused CPUs 0-3", said.getvalue())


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
        job = load().python_job(ci)
        self.assertIn('python3 -B tools/parallel_tests.py --jobs "$(nproc)" --shard "${{ matrix.shard }}/4"', job)
        self.assertNotIn("unittest discover", job)
        # D456: the matrix runs every shard the command names, once
        shards = re.search(r"^        shard: \[(.*)\]$", job, re.M).group(1)
        self.assertEqual(shards, ", ".join(str(k) for k in range(1, load().ci_job()[1] + 1)))
        tmpdir = re.search(r"export TMPDIR=(\S+) ", job).group(1)
        self.assertLessEqual(len(os.path.join(tmpdir, "v12345678")), 22, tmpdir)
        self.assertGreaterEqual(int(re.search(r"timeout-minutes: (\d+)", job).group(1)), 30)

    def test_ci_runs_the_oldest_python_and_the_newest(self):
        """D450: CI on 3.12 alone, and a check on this machine's 3.14 alone, each passed what the other failed. On the
        newest the engine runs on it too; on 3.12 it runs on Ubuntu's own /usr/bin/python3."""
        with open(os.path.join(helpers.REPO, ".github", "workflows", "ci.yml"), encoding="utf-8") as f:
            ci = f.read()
        job = load().python_job(ci)
        self.assertIn('python: ["3.12", "3.x"]', job)
        self.assertIn("python-version: ${{ matrix.python }}", job)
        self.assertIn('[[ "${{ matrix.python }}" == 3.12 ]] || engine=(--engine-python "$(command -v python3)")', job)
        self.assertIn('tools/parallel_tests.py --jobs "$(nproc)" --shard "${{ matrix.shard }}/4" "${engine[@]}"', job)


if __name__ == "__main__":
    unittest.main()
