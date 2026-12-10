"""Round 60, the marketplace review of #17608 (R60-1): cleaning up after a print ends only the processes the print
started. v0.1.7 ended outright every process of the person's that named a print's scratch folder on its command line or
had it as its TMPDIR, from the print itself and from the sweep every engine run makes: a viewer or an editor open on
that folder lost what it held. Now each browser a print starts, in a session of its own, is noted in the folder by its
number and its start, and only a noted process that is still that process is ended, with what descends from it and
what is in its session (D482). Every value is synthetic."""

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
import test_export
from test_print_scratch_gone import HeldCase, start_of
from vitruvian import cli, verbs_export

ENGINE = os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian")
# where a print notes each browser it starts, "<pid> <start>" a line: a later Vitruvian's sweep reads an earlier one's
NOTED = "started"


def alive(pid, start):
    """Process `pid` is still the one that started at `start`, and runs."""
    try:
        with open(f"/proc/{pid}/stat", encoding="utf-8") as f:
            fields = f.read().rsplit(")", 1)[1].split()
    except OSError:
        return False
    return fields[0] not in ("Z", "X") and fields[19] == str(start)


class NotThePrintsTest(unittest.TestCase):
    """A process the print did not start lives on, however it works in the folder."""

    def setUp(self):
        # the test's own TMPDIR, which its engine runs sweep: in a shared one another suite's run, or another mutant's,
        # could take the folder first (round 56)
        self.tmpdir = tempfile.mkdtemp(prefix="v-", dir="/tmp")
        self.addCleanup(shutil.rmtree, self.tmpdir, True)

    def left_folder(self):
        """A print's folder its run left: the page, and an owner whose number has since gone to another run."""
        path = tempfile.mkdtemp(prefix=verbs_export.SCRATCH_PREFIX, dir=self.tmpdir)
        with open(os.path.join(path, "export.html"), "w", encoding="utf-8") as f:
            f.write("<p>Weight 80 kg</p>")
        with open(os.path.join(path, verbs_export.OWNER), "w", encoding="utf-8") as f:
            f.write(f"{os.getpid()} 1\n")
        return path

    def bystander(self, folder, how):
        """A process of the person's that no print started, in a session of its own with a child, working in `folder`:
        naming the page on its command line, as a viewer open on it does, or with the folder as its TMPDIR. Each of
        the two as (pid, start)."""
        note = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "child")
        argv = ["/usr/bin/bash", "-c", 'sleep 300 & echo "$!" >"$0"; wait', note]
        env = dict(os.environ)
        if how == "command line":
            argv.append(os.path.join(folder, "export.html"))
        else:
            env["TMPDIR"] = folder
        proc = subprocess.Popen(
            argv,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        self.addCleanup(self.stop, proc)
        self.assertTrue(helpers.wait_for(lambda: os.path.exists(note) and os.path.getsize(note), timeout=30))
        with open(note, encoding="utf-8") as f:
            child = int(f.read())
        return (proc.pid, start_of(proc.pid)), (child, start_of(child))

    def stop(self, proc):
        """The bystander and its child, ended by their group before the bystander is reaped, while its number is still
        its own."""
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid, signal.SIGKILL)
        proc.wait()

    def assert_alive(self, *processes):
        for pid, start in processes:
            self.assertTrue(alive(pid, start), f"process {pid}, which no print started, was ended")

    def test_one_working_in_the_folder_outlives_its_removal(self):
        for how in ("command line", "TMPDIR"):
            with self.subTest(how=how):
                folder = self.left_folder()
                own, child = self.bystander(folder, how)
                verbs_export.remove(folder)
                self.assertFalse(os.path.lexists(folder))
                self.assert_alive(own, child)

    def test_one_working_in_the_folder_outlives_the_next_runs_sweep(self):
        for how in ("command line", "TMPDIR"):
            with self.subTest(how=how):
                folder = self.left_folder()
                own, child = self.bystander(folder, how)
                out, code = helpers.run(helpers.new_home(), "theme", env={"TMPDIR": self.tmpdir})
                self.assertEqual(code, 0, out)
                self.assertFalse(os.path.lexists(folder), "the sweep left the folder")
                self.assert_alive(own, child)

    def test_a_noted_number_since_given_to_another_process_is_never_signaled(self):
        """The folder notes a browser by a number another process has now, which works in the folder too: its start is
        not the noted one, so neither it nor what it started is touched."""
        folder = self.left_folder()
        (pid, start), child = self.bystander(folder, "TMPDIR")
        with open(os.path.join(folder, NOTED), "w", encoding="utf-8") as f:
            f.write(f"{pid} {int(start) + 1}\n")
        verbs_export.remove(folder)
        self.assertFalse(os.path.lexists(folder))
        self.assert_alive((pid, start), child)

    def test_the_note_is_where_a_later_vitruvian_reads_it(self):
        """A print a SIGKILL ended is cleaned up by the next engine run, which may be a later version's."""
        self.assertEqual(getattr(verbs_export, "STARTED", None), NOTED)


class HelperOfItsOwnTest(HeldCase):
    """A helper that left its browser's session is still the print's while its browser runs: it descends from it."""

    def env(self, does):
        return {**super().env(does), "FAKE_BROWSER_HELPER": "own-session"}

    def test_killed_outright_the_next_run_ends_its_browser_and_the_helper(self):
        engine = subprocess.Popen(
            [ENGINE, "export-pdf"],
            env=helpers.engine_env(test_export.sample_home(), env=self.env("hang")),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self.addCleanup(engine.wait)
        self.assertTrue(helpers.wait_for(self.browser_runs, timeout=60), "the browser never started")
        engine.kill()
        engine.wait()
        out, code = helpers.run(helpers.new_home(), "theme", env={"TMPDIR": self.tmpdir})
        self.assertEqual(code, 0, out)
        self.assert_all_gone()


class AskedFirstTest(HeldCase):
    """A print's own processes are asked to end (SIGTERM) and given a second before they are ended outright (SIGKILL),
    so a browser can close its profile as it would on its own."""

    def env(self, does, term="exit"):
        return {**super().env(does), "FAKE_BROWSER_TERM": term}

    def asked(self):
        """When the stand-in was asked to end, each time, in seconds since the epoch."""
        try:
            with open(self.seen + ".term", encoding="utf-8") as f:
                return [float(t.replace(",", ".")) for t in f.read().split()]
        except FileNotFoundError:
            return []

    def print_out_of_time(self, term):
        """export-pdf in this process, a stand-in that never prints, a print time of a second; when it returned."""
        env = helpers.engine_env(test_export.sample_home(), env=self.env("hang", term))
        mask = os.umask(0o077)
        self.addCleanup(os.umask, mask)
        with (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.object(verbs_export, "PRINT_SECONDS", 1),
            mock.patch.object(tempfile, "tempdir", self.tmpdir),
        ):
            ctx = cli.Ctx(os.environ, "", "auto")
            out, code = verbs_export.verb_export_pdf(ctx, [])
        self.assertEqual((code, out.get("error")), (cli.EXIT_REFUSED, "The browser did not print the PDF."), out)
        return time.time()

    def test_a_print_out_of_time_asks_its_browser_to_end_first(self):
        self.print_out_of_time("exit")
        self.assertEqual(len(self.asked()), 1, "the browser was never asked to end")
        self.assert_all_gone()

    def left_by_a_killed_run(self, term):
        """A print whose engine a SIGKILL ended, its browser still running; then the next run of another verb."""
        engine = subprocess.Popen(
            [ENGINE, "export-pdf"],
            env=helpers.engine_env(test_export.sample_home(), env=self.env("hang", term)),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self.addCleanup(engine.wait)
        self.assertTrue(helpers.wait_for(self.browser_runs, timeout=60), "the browser never started")
        engine.kill()
        engine.wait()
        out, code = helpers.run(helpers.new_home(), "theme", env={"TMPDIR": self.tmpdir})
        self.assertEqual(code, 0, out)

    def test_a_browser_a_killed_run_left_is_asked_to_end_first_by_the_next_run(self):
        self.left_by_a_killed_run("exit")
        self.assertEqual(len(self.asked()), 1, "the browser was never asked to end")
        self.assert_all_gone()

    def test_a_browser_a_killed_run_left_that_runs_on_when_asked_is_ended_outright(self):
        self.left_by_a_killed_run("stay")
        self.assertEqual(len(self.asked()), 1, "the browser was never asked to end")
        self.assert_all_gone()

    def test_one_that_runs_on_when_asked_is_ended_outright_a_second_later(self):
        returned = self.print_out_of_time("stay")
        asked = self.asked()
        self.assertEqual(len(asked), 1, "the browser was never asked to end")
        self.assert_all_gone()
        self.assertGreaterEqual(returned - asked[0], 0.9, "it was ended outright without its second")


if __name__ == "__main__":
    unittest.main()
