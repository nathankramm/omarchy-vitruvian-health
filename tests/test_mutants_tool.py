"""tools/mutants.py: a run stops at its first failed assertion, the pass rule stays, and the
changed-files mode never mistakes a bad commit for nothing to run."""

import ast
import contextlib
import importlib.util
import io
import json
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

    def test_the_verdict_is_the_runs_own_last_line(self):
        """A failure's message can hold another run's output, its "OK" at a line's start: the run's verdict is its
        last line (round 57: test_any_python's failure, quoting a run that passed, read as the mutant surviving)."""
        stderr, ran = run_suite("""
            class T(unittest.TestCase):
                def test_1(self):
                    note("1")
                    self.fail("another run said:\\n\\nRan 5 tests in 0.1s\\n\\nOK (skipped=3)")
        """)
        self.assertEqual(ran, ["1"])
        self.assertEqual(mutants.verdict_of(stderr), ("KILLED", ""))

    def test_an_assertion_before_any_test_is_no_kill(self):
        """An AssertionError raised in setUpClass (a helper's check of an engine run) is an error of the run, not a
        failed test: it names no suite, so no clean run of it could check the kill (round 57, "d1-10")."""
        stderr, ran = run_suite("""
            class T(unittest.TestCase):
                @classmethod
                def setUpClass(cls):
                    raise AssertionError("exit 3: ")
                def test_1(self):
                    note("1")
        """)
        self.assertEqual(ran, [])
        self.assertEqual(mutants.verdict_of(stderr), ("ERROR", "only errors, no failing assertion"))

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


class CleanBaselineTest(unittest.TestCase):
    """Round 54: a kill counts only when its suite passes on the engine as it is, run the way a mutant's suites are."""

    def suites(self, **sources):
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        for name, body in sources.items():
            with open(os.path.join(folder, name + ".py"), "w", encoding="utf-8") as f:
                f.write("import unittest\n\nclass T(unittest.TestCase):\n    def test_1(self):\n        " + body + "\n")
        return folder

    def test_a_suite_that_fails_or_crashes_on_the_engine_as_it_is_kills_nothing(self):
        folder = self.suites(test_good="pass", test_bad='self.fail("always")', test_crash='raise KeyError("x")')
        work = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        broken = mutants.clean_failures({"test_good", "test_bad", "test_crash"}, work, 2, tests=folder)
        self.assertEqual(broken, {"test_bad", "test_crash"})
        killed_by = {"a": "test_good", "b": "test_bad", "c": None, "d": "test_bad"}
        self.assertEqual(mutants.unkilled(killed_by, broken), ["b", "d"])

    def test_the_run_counts_such_a_kill_as_an_error_and_forgets_its_killer(self):
        """One mutant, "killed" by a suite that fails whatever the engine does: the run fails and records no killer."""
        folder = self.suites(test_bad='self.fail("always")')
        row = ("sample: a real change", "python/vitruvian/phase.py", "CUT_ABOVE_PCT = 14.5", "CUT_ABOVE_PCT = 13.5")
        with open(os.path.join(helpers.REPO, row[1]), encoding="utf-8") as f:
            self.assertEqual(f.read().count(row[2]), 1)
        killers = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "killers.json")
        patches = (
            mock.patch.object(mutants, "MUTANTS", [row]),
            mock.patch.object(mutants, "ORACLE_SUITES", ["test_bad"]),
            mock.patch.object(mutants, "TESTS", folder),
            mock.patch.object(mutants, "KILLERS", killers),
            mock.patch.dict(mutants.KILLED_BY, {}, clear=True),
            mock.patch.dict(mutants.FILE_KILLS, {}, clear=True),
            mock.patch.dict(mutants._TEXTS, {}, clear=True),
            mock.patch.object(mutants.clean_failures, "__defaults__", (folder,)),
        )
        out = io.StringIO()
        with contextlib.ExitStack() as stack:
            for patch in patches:
                stack.enter_context(patch)
            stack.enter_context(contextlib.redirect_stdout(out))
            code = mutants.main(["sample: a real change"])
        self.assertEqual(code, 1, out.getvalue())
        self.assertIn("killed only by test_bad, which fails on the engine as it is", out.getvalue())
        self.assertIn("0/1 mutants killed", out.getvalue())
        with open(killers, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {})

    def test_no_suite_names_a_word_only_one_runner_s_command_line_carries(self):
        """The fault itself: a stand-in for a running process named "unittest" as the word its command line holds."""
        here = os.path.join(helpers.REPO, "tests")
        for name in sorted(os.listdir(here)):
            if not (name.startswith("test_") and name.endswith(".py")) or name == "test_mutants_tool.py":
                continue
            with open(os.path.join(here, name), encoding="utf-8") as f:
                self.assertNotRegex(f.read(), r'"verb": "unittest"', name)

    def test_every_suite_it_tries_runs_the_mutants_engine(self):
        """A suite that runs bin/vitruvian from helpers.REPO runs the engine as it is under every mutant and kills
        none: test_lows29 did, and four rows only it kills read as survivors (round 57, R54-3). The mutant's copy is
        helpers.ENGINE_ROOT."""
        for suite in mutants.ORACLE_SUITES:
            with open(os.path.join(helpers.REPO, "tests", suite + ".py"), encoding="utf-8") as f:
                found = re.search(r'REPO,\s*"bin",\s*"vitruvian"', f.read())
            self.assertIsNone(found, f"{suite} runs the repo's engine, never a mutant's")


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


class OrderTest(unittest.TestCase):
    """Round 54: the whole list runs 1.9 hours clean, so a mutant with no known killer meets first the suites that run
    its lines and the ones whose text holds its words."""

    def test_a_suite_that_holds_the_mutants_words_scores_higher(self):
        with mock.patch.dict(mutants._TEXTS, {}, clear=True), mock.patch.dict(mutants._HOLDERS, {}, clear=True):
            # a word the mutant takes away
            word = mutants.said_score("test_print_restore_policy", "x = [restore_on_startup, 5]", "x = [5]")
            # only a figure differs: the line's own words
            figure = mutants.said_score("test_print_restore_policy", "restore_on_startup = 5", "restore_on_startup = 1")
            none = mutants.said_score("test_units", "restore_on_startup = 5", "restore_on_startup = 1")
        self.assertGreater(word, 0)
        self.assertEqual(figure, word)
        self.assertEqual(none, 0)

    def test_a_mutant_in_a_function_is_met_on_its_statement(self):
        old = "    if not os.path.exists(settings):\n        os.makedirs(os.path.dirname(settings), exist_ok=True)\n"
        lines = mutants.mutant_lines("python/vitruvian/verbs_export.py", old)
        with open(os.path.join(helpers.REPO, "python", "vitruvian", "verbs_export.py"), encoding="utf-8") as f:
            text = f.read().split("\n")
        self.assertEqual(list(lines), ["verbs_export.py"])
        first = min(lines["verbs_export.py"])
        self.assertEqual(text[first - 1], "    if not os.path.exists(settings):")
        self.assertIn(first + 3, lines["verbs_export.py"], "the whole statement, to its last line")

    def test_a_table_a_module_sets_is_met_in_the_functions_that_read_it(self):
        old = 'PROFILE_SETTINGS = \'{"session":{"restore_on_startup":5}}\''
        lines = mutants.mutant_lines("python/vitruvian/verbs_export.py", old)
        with open(os.path.join(helpers.REPO, "python", "vitruvian", "verbs_export.py"), encoding="utf-8") as f:
            text = f.read().split("\n")
        read_at = [n for n in lines["verbs_export.py"] if "PROFILE_SETTINGS" in text[n - 1]]
        self.assertEqual(len(read_at), 1, "profile_flag's body")
        self.assertNotIn(text.index(old) + 1, lines["verbs_export.py"], "never the line every suite runs on import")

    def test_what_can_t_be_told_leaves_every_suite(self):
        self.assertIsNone(mutants.mutant_lines("data/dictionary.json", ("waist", "ideal")))
        self.assertIsNone(mutants.mutant_lines("python/vitruvian/verbs_export.py", "no such text"))
        self.assertIsNone(mutants.mutant_lines("python/vitruvian/verbs_export.py", "import hashlib\n"))
        self.assertIsNone(mutants.candidates("python/vitruvian/verbs_export.py", "import hashlib\n"))

    def test_the_suites_that_run_its_lines_go_first_after_its_killer(self):
        old = "    if not os.path.exists(settings):\n        os.makedirs(os.path.dirname(settings), exist_ok=True)\n"
        rel = "python/vitruvian/verbs_export.py"
        line = min(mutants.mutant_lines(rel, old)["verbs_export.py"])
        runs_it, killer = mutants.ORACLE_SUITES[-1], mutants.ORACLE_SUITES[-2]
        cover = {s: {"verbs_export.py": frozenset()} for s in mutants.ORACLE_SUITES}
        cover[runs_it] = {"verbs_export.py": frozenset({line})}
        with mock.patch.dict(mutants.COVER, cover, clear=True):
            self.assertEqual(mutants.candidates(rel, old), {runs_it})
            with mock.patch.object(mutants, "known_killers", return_value={"m": killer}):
                order = mutants.suites_for(rel, "m", old, old.replace("not ", ""))
        self.assertEqual(order[:2], [killer, runs_it])
        self.assertEqual(sorted(order), sorted(mutants.ORACLE_SUITES))

    def test_the_rows_beside_a_mutant_and_its_name_say_where_to_look(self):
        """Measured with the known killers hidden: the suite that killed a neighboring row is the likeliest killer,
        then the one whose name holds the mutant's own words."""
        rows = [(f"line gear: row {n}", "python/vitruvian/plan_gear.py", "o", "n") for n in range(12)]
        beside, far = mutants.ORACLE_SUITES[-1], mutants.ORACLE_SUITES[-2]
        known = {"line gear: row 2": beside, "line gear: row 11": far}
        patches = (
            mock.patch.object(mutants, "MUTANTS", rows),
            mock.patch.dict(mutants._PLACES, {}, clear=True),
            mock.patch.object(mutants, "known_killers", return_value=known),
            mock.patch.dict(mutants.KILLED_BY, {}, clear=True),
        )
        with contextlib.ExitStack() as stack:
            for patch in patches:
                stack.enter_context(patch)
            self.assertEqual(mutants.nearby_killers("line gear: row 4"), {beside})
            order = mutants.suites_for("python/vitruvian/plan_gear.py", "line gear: row 4", "o", "n")
        self.assertEqual(order[0], beside)
        self.assertEqual(order[1], "test_line_gear_round44", "its name's words, in a suite's name")
        self.assertEqual(mutants.name_score("line gear: the row", "test_line_gear_round44"), 2)
        self.assertEqual(mutants.name_score("the and for: its", "test_line_gear_round44"), 0)

    def test_the_cover_run_notes_the_lines_of_a_test_and_of_the_engine_runs_it_starts(self):
        with open(os.path.join(helpers.REPO, "bin", "vitruvian"), encoding="utf-8") as f:
            if mutants.ENGINE_MAIN not in f.read():
                self.skipTest("this copy's bin/vitruvian is the golden capture's recorder, not the engine's own")
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        with open(os.path.join(folder, "test_one.py"), "w", encoding="utf-8") as f:
            f.write(
                "import os, subprocess, unittest\n"
                "from vitruvian import phase\n\n"
                "class T(unittest.TestCase):\n"
                "    def test_1(self):\n"
                "        cli = os.path.join(os.environ['VITRUVIAN_ENGINE_ROOT'], 'bin', 'vitruvian')\n"
                "        subprocess.run([cli, 'theme'], capture_output=True, check=True)\n"
            )
        work = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        out = os.path.join(work, "cover.json")
        with mock.patch.object(mutants, "ORACLE_SUITES", ["test_one"]), mock.patch.object(mutants, "TESTS", folder):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(mutants.cover(out, work, 1), 0)
        with open(out, encoding="utf-8") as f:
            table = json.load(f)
        self.assertIn("phase.py", table["test_one"], "the test's own import")
        self.assertIn("theme.py", table["test_one"], "the engine run it started")
        with mock.patch.dict(mutants.COVER, {}, clear=True):
            mutants.load_cover(out)
            self.assertTrue(mutants.COVER["test_one"]["cli.py"])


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
