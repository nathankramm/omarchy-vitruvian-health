"""Round 60 (R60-1, D482): what ending a noted run takes, and what it never touches. A run is noted by its number and
its start; it accounts for what descends from it and what is in the session it leads, and for nothing once its number
names another process. Every process here is the test's own and synthetic."""

import contextlib
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

import helpers
import test_export
from test_print_ends_its_own import alive
from test_print_scratch_gone import SETTLE_S, HeldCase, start_of, working_in
from vitruvian import cli, own_runs, runs, verbs_export


def scratch(name):
    return os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), name)


def tree(test, script, lines, session=True):
    """A bash run of `script`, in a session of its own, that writes `lines` pids to the file "$0": the run and those
    pids, each (pid, start). The group and each pid are ended when the test ends, the run before it is reaped."""
    pids = scratch("pids")
    proc = subprocess.Popen(
        ["/usr/bin/bash", "-c", script, pids],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=session,
    )
    test.addCleanup(proc.wait)
    test.addCleanup(end_by_hand, proc.pid)
    test.assertTrue(helpers.wait_for(lambda: written(pids) >= lines, timeout=30), "the run never started its own")
    with open(pids, encoding="utf-8") as f:
        found = [(int(p), int(start_of(int(p)))) for p in f.read().split()]
    for pid, start in found:
        test.addCleanup(end_one, pid, start)
    return (proc.pid, int(start_of(proc.pid))), found


def written(path):
    try:
        with open(path, encoding="utf-8") as f:
            return len(f.read().split())
    except FileNotFoundError:
        return 0


def end_by_hand(group):
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(group, signal.SIGKILL)


def end_one(pid, start):
    """A test's own process ended, only while it is still that process."""
    if alive(pid, start):
        os.kill(pid, signal.SIGKILL)


def gone(*processes):
    return helpers.wait_for(lambda: not any(alive(pid, start) for pid, start in processes), timeout=10)


class NoteTest(unittest.TestCase):
    def test_a_run_is_noted_by_its_number_and_start_for_its_owner_alone(self):
        child = subprocess.Popen(["sleep", "30"])
        self.addCleanup(child.wait)
        self.addCleanup(child.kill)
        path = scratch("started")
        self.assertEqual(own_runs.note(path, child.pid), (child.pid, int(start_of(child.pid))))
        self.assertEqual(own_runs.noted(path), [(child.pid, int(start_of(child.pid)))])
        self.assertEqual(os.stat(path).st_mode & 0o777, 0o600)

    def test_a_line_that_is_not_a_run_is_skipped(self):
        """Never 0, 1 or a negative number: a signal reads them as whole groups of processes."""
        path = scratch("started")
        with open(path, "w", encoding="utf-8") as f:
            f.write("\nabc\n12\n12 34 56\n0 5\n1 5\n-3 5\n12 x\n77 88\n")
        self.assertEqual(own_runs.noted(path), [(77, 88)])

    def test_a_folder_with_no_note_notes_nothing(self):
        self.assertEqual(own_runs.noted(scratch("started")), [])


class EndTest(unittest.TestCase):
    def test_a_noted_run_ends_with_all_it_started(self):
        """Its child in its session; its child in a session of its own, found by its parent; and one whose parent has
        gone, found by its session. A process of the same user outside all three lives on."""
        run, started = tree(
            self,
            'sleep 300 & echo "$!" >>"$0"; /usr/bin/setsid sleep 301 & echo "$!" >>"$0"; '
            '( sleep 302 & echo "$!" >>"$0" ); wait',
            3,
        )
        other_run, (other,) = tree(self, 'sleep 303 & echo "$!" >>"$0"; wait', 1)
        own_runs.end([run])
        self.assertTrue(gone(run, *started), "a process the run started still runs")
        self.assertTrue(alive(*other_run) and alive(*other), "a process the run did not start was ended")

    def test_a_session_whose_leader_is_not_yet_reaped_is_still_its_own(self):
        """As a print's browser is, until the engine has ended what it left: its number goes to no other process."""
        run, (left,) = tree(self, '( sleep 300 & echo "$!" >>"$0" ); exit 0', 1)
        self.assertTrue(helpers.wait_for(lambda: zombie(run[0]), timeout=10))
        own_runs.end([run])
        self.assertTrue(gone(left), "what the run left in its session still runs")

    def test_a_session_whose_leader_has_gone_is_never_signaled(self):
        """Once the run is reaped its number may go to another process, and so may a session by that number."""
        run, (left,) = tree(self, '( sleep 300 & echo "$!" >>"$0" ); exit 0', 1)
        self.assertTrue(helpers.wait_for(lambda: zombie(run[0]), timeout=10))
        os.waitpid(run[0], 0)
        own_runs.end([run])
        time.sleep(0.2)
        self.assertTrue(alive(*left), "a process found only by a number that may be another's was ended")

    def test_a_number_now_another_process_s_ends_nothing(self):
        run, started = tree(self, 'sleep 300 & echo "$!" >>"$0"; wait', 1)
        own_runs.end([(run[0], int(run[1]) + 1)])
        time.sleep(0.2)
        self.assertTrue(alive(*run))
        self.assertTrue(alive(*started[0]))

    def test_a_hold_is_taken_only_on_the_process_noted(self):
        child = subprocess.Popen(["sleep", "30"])
        self.addCleanup(child.wait)
        self.addCleanup(child.kill)
        start = int(start_of(child.pid))
        self.assertIsNone(own_runs._hold(child.pid, start + 1))
        fd = own_runs._hold(child.pid, start)
        self.assertIsNotNone(fd)
        if fd >= 0:
            os.close(fd)

    def test_without_pidfds_a_start_is_read_again_before_each_signal(self):
        """A kernel with no pidfd_open: a run is still ended, and a number now another's is still never signaled."""
        no_pidfd = mock.patch.object(os, "pidfd_open", side_effect=OSError(38, "Function not implemented"))
        run, started = tree(self, 'sleep 300 & echo "$!" >>"$0"; wait', 1)
        other_run, (other,) = tree(self, 'sleep 301 & echo "$!" >>"$0"; wait', 1)
        with no_pidfd:
            own_runs._signal(other[0], other[1] + 1, -1, signal.SIGKILL)
            own_runs.end([run])
        self.assertTrue(gone(run, *started), "with no pidfds the run went on")
        self.assertTrue(alive(*other_run) and alive(*other), "a number now another's was signaled")

    def test_the_engine_never_ends_itself(self):
        """Noted by mistake, the run doing the ending is left out."""
        python = os.path.join(helpers.ENGINE_ROOT, "python")
        script = (
            f"import sys; sys.path.insert(0, {python!r}); import os; from vitruvian import own_runs; "
            f"own_runs.end([own_runs.note({scratch('started')!r}, os.getpid())]); print('still here')"
        )
        done = subprocess.run([sys.executable, "-I", "-B", "-c", script], capture_output=True, text=True, timeout=60)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "still here"), done.stderr)


def zombie(pid):
    try:
        with open(f"/proc/{pid}/stat", encoding="utf-8") as f:
            return f.read().rsplit(")", 1)[1].split()[0] == "Z"
    except OSError:
        return False


class Told(BaseException):
    """The test process's own SIGTERM, so the engine's ending of itself ends the call instead."""


def told(signum, _frame):
    raise Told(signum)


class PrintInProcessCase(HeldCase):
    def print_here(self, does, **patches):
        """export-pdf in this process, with a print time of a second."""
        env = helpers.engine_env(test_export.sample_home(), env=self.env(does))
        mask = os.umask(0o077)
        self.addCleanup(os.umask, mask)
        with (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.object(verbs_export, "PRINT_SECONDS", 1),
            mock.patch.object(tempfile, "tempdir", self.tmpdir),
            contextlib.ExitStack() as stack,
        ):
            for target, name, value in patches.get("patched", ()):
                stack.enter_context(mock.patch.object(target, name, value))
            ctx = cli.Ctx(os.environ, "", "auto")
            return verbs_export.verb_export_pdf(ctx, [])


class StartTest(PrintInProcessCase):
    def setUp(self):
        super().setUp()
        self.browsers, self.folders = [], []

    def seen_starting(self, path, pid):
        """The browser and its folder, as the print notes it: it may be ended before it writes its own line."""
        self.browsers.append((pid, start_of(pid)))
        self.folders.append(os.path.dirname(path))
        self.addCleanup(end_one, pid, self.browsers[-1][1])
        # and a helper it started before it was ended, which its own line, never written, would have named
        self.addCleanup(end_by_hand, pid)

    def assert_nothing_left(self):
        self.assertEqual(len(self.browsers), 1)
        self.assertTrue(gone(*self.browsers), "the browser still runs")
        time.sleep(SETTLE_S)
        for _browser, helper, folder, *_ in self.browser_runs():
            self.assertFalse(working_in(int(helper), folder), "the helper still writes in the folder")
        self.assertFalse(os.path.lexists(self.folders[0]), "the record's page is left behind")

    def test_told_to_end_while_the_browser_starts_it_is_noted_and_ended(self):
        """SIGTERM before the browser is noted waits for the note: then the browser and its helper end, the folder
        goes, and the engine ends as told."""
        real = own_runs.note

        def note_after_a_sigterm(path, pid):
            self.seen_starting(path, pid)
            os.kill(os.getpid(), signal.SIGTERM)
            return real(path, pid)

        before = signal.signal(signal.SIGTERM, told)
        self.addCleanup(signal.signal, signal.SIGTERM, before)
        with self.assertRaises(Told):
            self.print_here("hang", patched=[(own_runs, "note", note_after_a_sigterm)])
        self.assert_nothing_left()

    def test_a_browser_that_can_not_be_noted_is_ended_at_once(self):
        def no_room(path, pid):
            """Once the browser has started its helper, which only its group still tells is the print's."""
            self.seen_starting(path, pid)
            self.assertTrue(helpers.wait_for(self.browser_runs, timeout=30), "the browser never started")
            raise OSError(28, "No space left on device")

        out, code = self.print_here("hang", patched=[(own_runs, "note", no_room)])
        self.assertEqual((code, out.get("error")), (cli.EXIT_REFUSED, "The browser did not print the PDF."), out)
        self.assert_nothing_left()

    def test_with_no_process_table_the_print_still_ends_its_own(self):
        """Where nothing can be noted, the browser's group is ended before it is reaped, while its number is its own."""
        missing = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "no-proc")
        out, code = self.print_here("hang", patched=[(runs, "PROC", missing)])
        self.assertEqual((code, out.get("error")), (cli.EXIT_REFUSED, "The browser did not print the PDF."), out)
        self.assert_all_gone()


if __name__ == "__main__":
    unittest.main()
