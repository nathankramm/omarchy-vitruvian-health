"""Round 56, item 21: a print's scratch folder, where the record waits as a page for the browser, goes on every way out
of export-pdf and plan-pdf: printed, failed, timed out, the browser dead, the engine told to end (SIGTERM, SIGHUP,
SIGINT), and, after a SIGKILL, at the next engine run of any verb. It is 0700 while it is there, the page 0600.

v0.1.3 under Omarchy's restore-the-last-session policy timed out after 90 s and left the folder: Chromium's network
service wrote in the profile while it went (round 56's run on this machine). A stand-in browser holds the folder the
same way: a helper that carries it only as its TMPDIR writes in it every 50 ms, and puts it back if it goes while the
helper runs. Every value is synthetic."""

import contextlib
import os
import shutil
import signal
import subprocess
import tempfile
import time
import unittest
from unittest import mock

import helpers
import scenarios
import test_export
from vitruvian import cli, runs, verbs_export

HOLDS = os.path.join(helpers.FIXTURES, "fake-browser-holds")
ENGINE = os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian")
# the helper writes every 50 ms: a folder still gone after this many is gone for good
SETTLE_S = 0.4
# a print in this process that has not ended by then never will
BOUND_S = 60


def working_in(pid, folder):
    """True while process `pid` works in `folder`: the stand-in names it on its command line, its helper carries it as
    its TMPDIR. Never another process given the same number."""
    mark = os.fsencode(folder)
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            if mark + b"/" in f.read():
                return True
        with open(f"/proc/{pid}/environ", "rb") as f:
            return b"TMPDIR=" + mark in f.read().split(b"\0")
    except OSError:
        return False


def start_of(pid):
    """When process `pid` started, read here and not by the engine's own code."""
    with open(f"/proc/{pid}/stat", encoding="utf-8") as f:
        return f.read().rsplit(")", 1)[1].split()[19]


class NeverEnded(BaseException):
    """Raised in this process when a print outlives BOUND_S, past any `except Exception` of the engine's."""


@contextlib.contextmanager
def bounded(seconds):
    """A print in this process that hangs fails the test, and its cleanup ends what it started (round 65: an engine
    that waited on a hanging browser first hung the test until the mutant run killed it outright, and the stand-in and
    its helper ran on, writing in /tmp)."""

    def ring(_signum, _frame):
        raise NeverEnded(f"the print did not end in {seconds} s")

    before = signal.signal(signal.SIGALRM, ring)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, before)


def zombie(pid):
    with open(f"/proc/{pid}/stat", encoding="utf-8") as f:
        return f.read().rsplit(")", 1)[1].split()[0] == "Z"


class HeldCase(unittest.TestCase):
    def setUp(self):
        # a TMPDIR of the test's own, short enough for the browser's socket, so the print's folder is made in it and not
        # in /tmp, where an engine run of another suite, or another mutant's, could take one this run left and the
        # test would pass on an engine that left it (round 56's mutant run). Removed after what is left is ended.
        self.tmpdir = tempfile.mkdtemp(prefix="v-", dir="/tmp")
        self.addCleanup(shutil.rmtree, self.tmpdir, True)
        self.seens = []
        self.new_print()
        self.addCleanup(self.end_what_is_left)

    def new_print(self):
        """Where the stand-in notes its runs from now on."""
        self.seen = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "seen")
        self.seens.append(self.seen)

    def env(self, does):
        return test_export.env(
            VITRUVIAN_BROWSERS=HOLDS, FAKE_BROWSER_DOES=does, FAKE_BROWSER_SEEN=self.seen, TMPDIR=self.tmpdir
        )

    def browser_runs(self, seen=None):
        """Each browser run: its pid, its helper's, the scratch folder, the folder's mode and the page's."""
        try:
            with open(seen or self.seen, encoding="utf-8") as f:
                return [line.split() for line in f.read().splitlines()]
        except FileNotFoundError:
            return []

    def end_what_is_left(self):
        """What the engine failed to end is ended here, so a failing test leaves nothing writing; only a process that
        still works in its print's folder, never a number reused."""
        for seen in self.seens:
            for browser, helper, folder, *_ in self.browser_runs(seen):
                for pid in (int(browser), int(helper)):
                    if working_in(pid, folder):
                        os.kill(pid, signal.SIGKILL)

    def assert_all_gone(self, runs=1):
        seen = self.browser_runs()
        self.assertEqual(len(seen), runs, seen)
        time.sleep(SETTLE_S)
        for browser, helper, folder, folder_mode, page_mode in seen:
            self.assertEqual((folder_mode, page_mode), ("700", "600"), "the record's page is the person's alone")
            self.assertEqual(os.path.dirname(folder), self.tmpdir)
            self.assertTrue(os.path.basename(folder).startswith(verbs_export.SCRATCH_PREFIX), folder)
            self.assertFalse(working_in(int(helper), folder), "the helper still writes in the folder")
            self.assertFalse(working_in(int(browser), folder), "the browser still runs")
            self.assertFalse(os.path.lexists(folder), "the record's page is left behind")


class EveryEndTest(HeldCase):
    def test_a_print_that_prints(self):
        out, code = helpers.run(test_export.sample_home(), "export-pdf", env=self.env("print"))
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.isfile(out["pdf"]))
        self.assert_all_gone()

    def test_a_plan_print_through_both_passes(self):
        out, code = helpers.run(test_export.sample_home(), "plan-pdf", env=self.env("print"))
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.isfile(out["pdf"]))
        self.assertEqual(len({run[2] for run in self.browser_runs()}), 1, "one folder for both passes")
        self.assert_all_gone(runs=2)

    def test_a_browser_that_prints_nothing(self):
        out, code = helpers.run(test_export.sample_home(), "export-pdf", env=self.env("fail"), check=False)
        self.assertEqual((code, out.get("error")), (1, "The browser did not print the PDF."), out)
        self.assert_all_gone()

    def test_a_browser_that_crashes_twice(self):
        """A run that dies by a signal gets one more (TRIES), and each leaves its helper behind."""
        out, code = helpers.run(test_export.sample_home(), "export-pdf", env=self.env("crash"), check=False)
        self.assertEqual((code, out.get("error")), (1, "The browser did not print the PDF."), out)
        self.assert_all_gone(runs=verbs_export.TRIES)

    def test_a_print_that_times_out(self):
        """In this process, with a time of a second, not 90."""
        home = test_export.sample_home()
        env = helpers.engine_env(home, env=self.env("hang"))
        mask = os.umask(0o077)
        self.addCleanup(os.umask, mask)
        with (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.object(verbs_export, "PRINT_SECONDS", 1),
            mock.patch.object(tempfile, "tempdir", self.tmpdir),
            bounded(BOUND_S),
        ):
            ctx = cli.Ctx(os.environ, "", "auto")
            try:
                out, code = verbs_export.verb_export_pdf(ctx, [])
            except NeverEnded as gone:
                self.fail(str(gone))
        self.assertEqual((code, out.get("error")), (cli.EXIT_REFUSED, "The browser did not print the PDF."), out)
        self.assert_all_gone()
        self.assertEqual(signal.getsignal(signal.SIGTERM), signal.SIG_DFL, "the engine's own handler is put back")


def started_with(ignored=()):
    """The engine's signals as its parent hands them on: the three ending ones heard, or some ignored. A test run under
    nohup, or in a shell's background, would otherwise hand on its own."""

    def set_them():
        for sig in verbs_export.ENDING:
            signal.signal(sig, signal.SIG_IGN if sig in ignored else signal.SIG_DFL)

    return set_them


class EngineEndedTest(HeldCase):
    def hanging_print(self, home, ignored=()):
        engine = subprocess.Popen(
            [ENGINE, "export-pdf"],
            env=helpers.engine_env(home, env=self.env("hang")),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            preexec_fn=started_with(ignored),
        )
        self.addCleanup(self.reap, engine)
        self.assertTrue(helpers.wait_for(self.browser_runs, timeout=60), "the browser never started")
        return engine

    def reap(self, engine):
        if engine.poll() is None:
            engine.kill()
        engine.wait()

    def test_told_to_end_it_ends_its_browser_and_takes_the_page_first(self):
        for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
            with self.subTest(signal=sig.name):
                self.new_print()
                engine = self.hanging_print(test_export.sample_home())
                os.kill(engine.pid, sig)
                try:
                    engine.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    self.fail("the engine did not end")
                self.assertEqual(engine.returncode, -sig, "it ends as it was told")
                self.assert_all_gone()

    def test_a_signal_it_was_started_ignoring_ends_nothing(self):
        """The window starts the engine in the background, where SIGINT is ignored: Ctrl-C in a terminal elsewhere is
        none of its print's business."""
        engine = self.hanging_print(test_export.sample_home(), ignored=(signal.SIGINT,))
        os.kill(engine.pid, signal.SIGINT)
        time.sleep(SETTLE_S)
        self.assertIsNone(engine.poll(), "an ignored signal ended the print")
        os.kill(engine.pid, signal.SIGTERM)
        engine.wait(timeout=30)
        self.assert_all_gone()

    def test_killed_outright_the_next_run_of_any_verb_takes_it(self):
        engine = self.hanging_print(test_export.sample_home())
        [(browser, helper, folder, *_)] = self.browser_runs()
        engine.kill()
        engine.wait()
        time.sleep(SETTLE_S)
        self.assertTrue(os.path.isdir(folder), "nothing runs in an engine killed outright")
        self.assertTrue(working_in(int(helper), folder))
        self.assertEqual(os.path.dirname(folder), self.tmpdir)
        out, code = helpers.run(helpers.new_home(), "theme", env={"TMPDIR": self.tmpdir})
        self.assertEqual(code, 0, out)
        self.assert_all_gone()


class TheHelperStaysInItsFolderTest(unittest.TestCase):
    """Round 65: the stand-in's helper writes only under the folder that holds its print's, the test's own, and ends
    once that goes: one a killed test left made its folder in /tmp again every 50 ms until it was ended by hand."""

    def start(self, own, profile):
        """The stand-in, hanging, its print's folder in `own`: (its helper's pid, the folder)."""
        folder = os.path.join(own, verbs_export.SCRATCH_PREFIX + "x")
        os.mkdir(folder, 0o700)
        page = os.path.join(folder, "export.html")
        with open(page, "w", encoding="utf-8") as f:
            f.write("<p>synthetic</p>")
        seen = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "seen")
        env = {"PATH": os.environ["PATH"], "TMPDIR": folder, "FAKE_BROWSER_DOES": "hang", "FAKE_BROWSER_SEEN": seen}
        quiet = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
        argv = [HOLDS, f"--user-data-dir={profile}", "--dump-dom", "file://" + page]
        browser = subprocess.Popen(argv, env=env, start_new_session=True, **quiet)
        self.addCleanup(browser.wait)
        self.addCleanup(self.end_session, browser.pid)
        self.assertTrue(helpers.wait_for(lambda: os.path.isfile(seen), timeout=30), "the stand-in never started")
        with open(seen, encoding="utf-8") as f:
            return int(f.read().split()[1]), folder

    def end_session(self, sid):
        try:
            os.killpg(sid, signal.SIGKILL)
        except OSError:
            pass

    def test_once_the_tests_folder_goes_the_helper_ends_and_never_makes_it_again(self):
        own = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        helper, folder = self.start(own, os.path.join(own, verbs_export.SCRATCH_PREFIX + "x", "profile"))
        state = os.path.join(folder, "profile", "Default", "state.tmp")
        self.assertTrue(helpers.wait_for(lambda: os.path.isfile(state), timeout=30), "the helper never wrote")
        # the helper may put a folder back between a removal's steps: removed until it stays gone
        self.assertTrue(helpers.wait_for(lambda: shutil.rmtree(own, True) or not os.path.lexists(own), timeout=10))
        time.sleep(SETTLE_S)
        self.assertFalse(os.path.lexists(own), "the helper made the test's folder again")
        self.assertTrue(helpers.wait_for(lambda: not working_in(helper, folder), timeout=10), "the helper runs on")

    def test_a_profile_outside_the_tests_folder_is_never_written(self):
        own = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        elsewhere = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "profile")
        helper, folder = self.start(own, elsewhere)
        time.sleep(SETTLE_S)
        self.assertTrue(working_in(helper, folder), "it still holds its print's folder")
        self.assertFalse(os.path.lexists(elsewhere), "the helper wrote outside the test's folder")


class StartedTest(unittest.TestCase):
    def test_a_run_that_has_ended_has_no_start_though_its_parent_has_not_reaped_it(self):
        child = subprocess.Popen(["sleep", "30"])
        self.addCleanup(child.wait)
        self.assertEqual(str(runs.started(child.pid)), start_of(child.pid))
        child.kill()
        self.assertTrue(helpers.wait_for(lambda: zombie(child.pid), timeout=10))
        self.assertIsNone(runs.started(child.pid))


class SweepTest(unittest.TestCase):
    """The next run takes a folder whose run has ended at once, and never one whose run still prints. Each test's
    folders are in a TMPDIR of its own, which its engine run sweeps: in a shared one, any other engine run, of another
    suite or another mutant's, could take a folder first, and this run's rule would go untried (round 56)."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])

    def sweep(self, home=None, *args):
        """An engine run of any verb, `theme` by default, in the test's own TMPDIR."""
        return helpers.run(home or helpers.new_home(), *(args or ("theme",)), env={"TMPDIR": self.tmpdir})

    def folder(self, owner, age=5, tag=""):
        path = tempfile.mkdtemp(prefix=verbs_export.SCRATCH_PREFIX + tag, dir=self.tmpdir)
        with open(os.path.join(path, "export.html"), "w", encoding="utf-8") as f:
            f.write("<p>Weight 80 kg</p>")
        with open(os.path.join(path, verbs_export.OWNER), "w", encoding="utf-8") as f:
            f.write(owner)
        then = time.time() - age
        os.utime(path, (then, then))
        return path

    def test_a_print_still_running_keeps_its_folder_however_old(self):
        mine = self.folder(f"{os.getpid()} {start_of(os.getpid())}\n", age=verbs_export.LEFT_SECONDS + 60)
        self.sweep()
        self.assertTrue(os.path.isfile(os.path.join(mine, "export.html")))

    def test_one_whose_run_has_ended_goes_however_new(self):
        ended = subprocess.Popen(["sleep", "30"])
        owner = f"{ended.pid} {start_of(ended.pid)}\n"
        ended.kill()
        ended.wait()
        left = self.folder(owner)
        self.sweep()
        self.assertFalse(os.path.lexists(left))

    def test_a_number_given_to_a_later_run_is_not_that_run(self):
        """The test's own pid with another start: a run that ended, its number since given to this one."""
        reused = self.folder(f"{os.getpid()} 1\n")
        self.sweep()
        self.assertFalse(os.path.lexists(reused))

    def test_delete_everything_takes_its_own_whoever_runs_it(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        own = self.folder(f"{os.getpid()} {start_of(os.getpid())}\n", tag=verbs_export.folder_tag(home))
        out, code = self.sweep(home, "delete-all", "--confirm", "delete")
        self.assertEqual(code, 0, out)
        self.assertFalse(os.path.lexists(own))


if __name__ == "__main__":
    unittest.main()
