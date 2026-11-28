"""tools/mutants.py: a run stops at its first failed assertion, the pass rule stays, and the
changed-files mode never mistakes a bad commit for nothing to run."""

import ast
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest import mock

import helpers

TOOLS = os.path.join(helpers.REPO, "tools")
spec = importlib.util.spec_from_file_location("mutants_tool", os.path.join(TOOLS, "mutants.py"))
mutants = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mutants)


def run_suite(source):
    """Runs one test file through tools/first_failure.py: (stderr, the tests that ran)."""
    folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    ran = os.path.join(folder, "ran")
    head = f"import unittest\n\ndef note(name):\n    open({ran!r}, 'a').write(name + chr(10))\n\n"
    with open(os.path.join(folder, "test_sample_suite.py"), "w", encoding="utf-8") as f:
        f.write(head + textwrap.dedent(source))
    proc = subprocess.run(
        [sys.executable, "-B", mutants.RUNNER, "test_sample_suite"],
        cwd=folder,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if not os.path.exists(ran):
        return proc.stderr, []
    with open(ran, encoding="utf-8") as f:
        return proc.stderr, f.read().split()


class RowShapeTest(unittest.TestCase):
    def test_every_row_has_its_four_fields(self):
        """A merged row reads as one mutant and stops the run at that row, hours in (D183)."""
        with open(os.path.join(helpers.REPO, "tools", "mutants.py"), encoding="utf-8") as f:
            tree = ast.parse(f.read())
        rows = next(n.value for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == "MUTANTS")
        self.assertEqual([len(r.elts) for r in rows.elts if len(r.elts) != 4], [])


class FirstFailureTest(unittest.TestCase):
    def test_a_failed_assertion_ends_the_run(self):
        stderr, ran = run_suite("""
            class T(unittest.TestCase):
                def test_1(self):
                    note("1")
                    self.fail("killed")
                def test_2(self):
                    note("2")
        """)
        self.assertEqual(ran, ["1"])
        self.assertEqual(mutants.verdict_of(stderr), ("KILLED", ""))

    def test_a_crash_runs_on_to_the_assertion_that_kills(self):
        """unittest's own -f would stop at the crash, and the mutant would read ERROR."""
        stderr, ran = run_suite("""
            class T(unittest.TestCase):
                def test_1(self):
                    note("1")
                    raise KeyError("crash")
                def test_2(self):
                    note("2")
                    self.fail("killed")
                def test_3(self):
                    note("3")
        """)
        self.assertEqual(ran, ["1", "2"])
        self.assertEqual(mutants.verdict_of(stderr), ("KILLED", ""))

    def test_crashes_alone_are_no_kill(self):
        stderr, ran = run_suite("""
            class T(unittest.TestCase):
                def test_1(self):
                    note("1")
                    raise KeyError("crash")
                def test_2(self):
                    note("2")
                    raise KeyError("crash")
        """)
        self.assertEqual(ran, ["1", "2"])
        self.assertEqual(mutants.verdict_of(stderr), ("ERROR", "only errors, no failing assertion"))

    def test_a_failed_subtest_ends_the_run(self):
        stderr, ran = run_suite("""
            class T(unittest.TestCase):
                def test_1(self):
                    note("1")
                    with self.subTest(case="a"):
                        self.fail("killed")
                def test_2(self):
                    note("2")
        """)
        self.assertEqual(ran, ["1"])
        self.assertEqual(mutants.verdict_of(stderr), ("KILLED", ""))

    def test_a_clean_run_survives(self):
        stderr, ran = run_suite("""
            class T(unittest.TestCase):
                def test_1(self):
                    note("1")
                def test_2(self):
                    note("2")
        """)
        self.assertEqual(ran, ["1", "2"])
        self.assertEqual(mutants.verdict_of(stderr), ("SURVIVED", ""))


class PassRuleTest(unittest.TestCase):
    def test_no_verdict_line_is_an_instrument_fault(self):
        self.assertEqual(mutants.verdict_of("Traceback: killed by a signal"), ("ERROR", "no unittest verdict line"))


class ChangedFilesTest(unittest.TestCase):
    def repo(self):
        root = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])

        def git(*args):
            cmd = ["git", "-C", root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args]
            subprocess.run(cmd, check=True, capture_output=True)

        git("init", "-q")
        for name in ("a.py", "b.py"):
            with open(os.path.join(root, name), "w", encoding="utf-8") as f:
                f.write("1\n")
        git("add", "a.py", "b.py")
        git("commit", "-q", "-m", "first")
        return root, git

    def test_a_committed_edited_and_new_file_all_count(self):
        root, git = self.repo()
        with open(os.path.join(root, "a.py"), "w", encoding="utf-8") as f:
            f.write("2\n")
        git("add", "a.py")
        git("commit", "-q", "-m", "second")
        with open(os.path.join(root, "b.py"), "w", encoding="utf-8") as f:
            f.write("2\n")
        with open(os.path.join(root, "c.py"), "w", encoding="utf-8") as f:
            f.write("1\n")
        self.assertEqual(mutants.changed_files("HEAD~1", root), {"a.py", "b.py", "c.py"})

    def test_nothing_changed_is_an_empty_set(self):
        root, _ = self.repo()
        self.assertEqual(mutants.changed_files("HEAD", root), set())

    def test_a_bad_commit_is_none_never_nothing_to_run(self):
        root, _ = self.repo()
        self.assertIsNone(mutants.changed_files("no-such-commit", root))

    def test_a_bad_commit_stops_the_tool(self):
        self.assertEqual(mutants.main(["--since", "no-such-commit"]), 2)


class SelectTest(unittest.TestCase):
    ROWS = [
        ("ideal: a", "python/x.py", "o", "n"),
        ("ideal: b", "data/d.json", ("m", "k"), 1),
        ("c", "python/y.py", "o", "n"),
    ]

    def test_only_the_changed_targets_run(self):
        self.assertEqual([m[0] for m in mutants.select(self.ROWS, [], {"python/x.py"})], ["ideal: a"])

    def test_a_dictionary_mutant_follows_its_own_file(self):
        self.assertEqual([m[0] for m in mutants.select(self.ROWS, [], {"data/d.json"})], ["ideal: b"])

    def test_names_narrow_the_changed_set(self):
        changed = {"python/x.py", "python/y.py"}
        self.assertEqual([m[0] for m in mutants.select(self.ROWS, ["ideal"], changed)], ["ideal: a"])

    def test_no_commit_means_every_named_mutant(self):
        self.assertEqual(len(mutants.select(self.ROWS, [], None)), 3)

    def test_nothing_changed_runs_nothing(self):
        self.assertEqual(mutants.select(self.ROWS, [], set()), [])


class KillerTest(unittest.TestCase):
    def test_the_first_failed_assertions_suite(self):
        err = "FAIL: test_x (test_symptoms.SomeTest.test_x)\nFAIL: test_y (test_other.T.test_y)\n"
        self.assertEqual(mutants.killer_of(err), "test_symptoms")
        self.assertIsNone(mutants.killer_of("OK\n"))

    def test_a_files_killers_run_first_for_its_next_mutant(self):
        suite = mutants.ORACLE_SUITES[-1]
        with mock.patch.dict(mutants.FILE_KILLS, {"python/vitruvian/plan.py": {suite: 3}}, clear=True):
            self.assertEqual(mutants.suites_for("python/vitruvian/plan.py", "another")[0], suite)
            self.assertNotEqual(mutants.suites_for("python/vitruvian/units.py", "another")[0], suite)

    def test_a_known_killer_runs_first(self):
        suite = mutants.ORACLE_SUITES[-1]
        with mock.patch.object(mutants, "known_killers", return_value={"some mutant": suite}):
            self.assertEqual(mutants.suites_for("python/vitruvian/plan.py", "some mutant")[0], suite)


class SuitesTest(unittest.TestCase):
    def test_a_mutant_runs_every_suite_its_modules_first(self):
        """Round 36: the same suites, those that name the target's module first, each group in the list's order."""
        order = mutants.suites_for("python/vitruvian/plan_intake.py")
        self.assertEqual(sorted(order), sorted(mutants.ORACLE_SUITES))
        here = os.path.join(helpers.REPO, "tests")

        def names_it(suite):
            with open(os.path.join(here, suite + ".py"), encoding="utf-8") as f:
                text = f.read()
                return re.search(r"\bplan_intake\.|^(?:from|import)\b[^\n]*\bplan_intake\b", text, re.M) is not None

        flags = [names_it(suite) for suite in order]
        self.assertIn(True, flags)
        self.assertEqual(flags, sorted(flags, reverse=True))
        # within each, the cheapest measured run first
        seconds = mutants.suite_seconds()
        named = [s for s, flag in zip(order, flags, strict=True) if flag]
        times = [seconds.get(s, mutants.SLOW) for s in named]
        self.assertEqual(times, sorted(times))

    def test_the_order_loses_no_suite(self):
        self.assertEqual(len(mutants.ORACLE_SUITES), len(set(mutants.ORACLE_SUITES)))
        here = os.path.join(helpers.REPO, "tests")
        for suite in mutants.ORACLE_SUITES:
            self.assertTrue(os.path.exists(os.path.join(here, suite + ".py")), suite)


if __name__ == "__main__":
    unittest.main()
