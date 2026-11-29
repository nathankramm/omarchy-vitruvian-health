"""The engine's own print through the real browser at every TMPDIR length where its choice of folder changes, and the
browser's own limit (round 50, D451; tests/test_print_tmpdir.py checks every length from 1 to 200 without a browser).
Not a mutant suite: mutants never start a browser. Every value is synthetic."""

import json
import os
import subprocess
import unittest

import helpers
import scenarios
import test_export
import test_plan_pdf
from test_export_pdf import BROWSER
from test_print_tmpdir import SHORT, SOCKET_MAX, SOCKETS, Folders
from vitruvian import verbs_export

# its hand-made plans show as saved, never held to the check again (test_plan_pdf)
setUpModule, tearDownModule = test_plan_pdf.setUpModule, test_plan_pdf.tearDownModule
# the lengths where the engine's choice changes, the old limit's two sides, and the ends; None is TMPDIR unset
EDGES = (None, 1, 4, 22, 23, 24, 30, 40, 41, 62, 63, 107, 200)


def print_under(verb, home, tmpdir, cwd=None):
    """A real print with TMPDIR as given (None: unset): the engine's answer and its exit."""
    env = helpers.engine_env(home, env=test_export.env(VITRUVIAN_BROWSERS=BROWSER))
    for name in ("TMPDIR", "TEMP", "TMP"):
        env.pop(name, None)
    if tmpdir is not None:
        env["TMPDIR"] = tmpdir
    bin_path = os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian")
    proc = subprocess.run([bin_path, verb], capture_output=True, text=True, env=env, cwd=cwd, timeout=600)
    return proc.stdout, proc.returncode


@unittest.skipUnless(BROWSER and os.path.isdir(SHORT) and os.access(SHORT, os.W_OK), "needs Chromium or Chrome")
class RealPrintTest(unittest.TestCase):
    """The engine's own run through the real browser, at every length where its choice of folder changes."""

    def assert_printed(self, out, code):
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.isfile(json.loads(out)["pdf"] or ""), out)

    def test_the_record_prints_at_every_edge(self):
        folders = Folders(self)
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        for n in EDGES:
            with self.subTest(length=n):
                self.assert_printed(*print_under("export-pdf", home, None if n is None else folders.of(n)))

    def test_the_plan_prints_where_it_failed(self):
        folders = Folders(self)
        home = test_plan_pdf.sample_home()
        for n in (24, 40, 200):
            with self.subTest(length=n):
                self.assert_printed(*print_under("plan-pdf", home, folders.of(n)))

    def test_a_relative_tmpdir_reads_from_where_the_engine_runs(self):
        """One character, "t", in a folder whose own path is long: Python reads it as that whole path."""
        where = os.path.join(Folders(self).holder, "w" * 60)
        os.makedirs(os.path.join(where, "t"))
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        self.assert_printed(*print_under("export-pdf", home, "t", cwd=where))


def product(found):
    said = subprocess.run([found, "--version"], capture_output=True, text=True, timeout=60).stdout
    return next((name for name in SOCKETS if said.startswith(name)), None)


@unittest.skipUnless(BROWSER and product(BROWSER), "needs Chromium or Google Chrome")
class TheLimitTest(unittest.TestCase):
    """The room the engine leaves is the browser's own: the longest TMPDIR it can be given prints, one more aborts."""

    def run_with(self, tmpdir):
        page = os.path.join(tmpdir, "page.html")
        with open(page, "w", encoding="utf-8") as f:
            f.write("<html><body><p>Weight 80 kg</p></body></html>")
        out = os.path.join(tmpdir, "out.pdf")
        argv = [BROWSER, *verbs_export.BROWSER_FLAGS, f"--user-data-dir={tmpdir}/profile", f"--print-to-pdf={out}"]
        env = {**os.environ, "TMPDIR": tmpdir}
        run = subprocess.run([*argv, "file://" + page], capture_output=True, text=True, env=env, timeout=90)
        return os.path.isfile(out), run.stderr

    def test_one_byte_past_the_socket_aborts(self):
        socket = SOCKETS[product(BROWSER)]
        longest = SOCKET_MAX - len(os.sep + socket)
        folders = Folders(self)
        printed, said = self.run_with(folders.of(longest))
        self.assertTrue(printed, said[-600:])
        printed, said = self.run_with(folders.of(longest + 1))
        self.assertFalse(printed)
        self.assertIn("Socket path too long", said)


if __name__ == "__main__":
    unittest.main()
