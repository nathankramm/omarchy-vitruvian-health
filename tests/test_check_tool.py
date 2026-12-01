"""D469 (round 54; R53-3, R53-4, R52-5): tools/check.sh's CI step on any machine, and no Quickshell left behind.

- CI's HOME stands outside every temporary folder. In check.sh's scratch folder, which is under /tmp when TMPDIR is
  unset, a path under ~ read as scratch, and test_guard's and test_round38_files' tests failed on both Pythons.
- A run asks for its CPUs as it starts and runs unpinned where the kernel refuses them. intel_lpmd parked the CPUs
  between check.sh's try and its run, and the run died before a test.
- An offscreen Quickshell that crashed starts itself again outside its bench's timeout. Its bench ends it by its
  config's folder, and check.sh's last step finds one that carries the check's own mark. The live shell is offscreen
  nowhere and carries no mark."""

import os
import signal
import subprocess
import tempfile
import time
import unittest
from unittest import mock

import helpers

TOOLS = os.path.join(helpers.REPO, "tools")
CHECK = os.path.join(TOOLS, "check.sh")


def check_text():
    with open(CHECK, encoding="utf-8") as f:
        return f.read()


def scratch():
    return tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])


class CiHomeTest(unittest.TestCase):
    def function(self):
        text = check_text()
        start = text.index("ci_home() {\n")
        return text[start : text.index("\n}\n", start) + 3]

    def made(self, **env):
        state = os.path.join(scratch(), "state")
        full = {"PATH": os.environ["PATH"], "HOME": os.path.join(scratch(), "person"), "XDG_STATE_HOME": state, **env}
        done = subprocess.run(["bash", "-c", self.function() + "ci_home"], capture_output=True, text=True, env=full)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip(), state

    def test_it_is_made_in_the_state_folder_whatever_tmpdir_is(self):
        elsewhere = scratch()
        for tmpdir in ({}, {"TMPDIR": "/tmp"}, {"TMPDIR": elsewhere}):
            with self.subTest(tmpdir=tmpdir):
                home, state = self.made(**tmpdir)
                self.assertTrue(os.path.isdir(home))
                self.assertEqual(os.path.dirname(home), state)
        self.assertFalse(self.made(TMPDIR=elsewhere)[0].startswith(elsewhere + os.sep))

    def test_with_no_state_folder_named_it_is_under_the_home_s_own(self):
        person = os.path.join(scratch(), "person")
        done = subprocess.run(
            ["bash", "-c", self.function() + "ci_home"],
            capture_output=True,
            text=True,
            env={"PATH": os.environ["PATH"], "HOME": person},
        )
        self.assertEqual(os.path.dirname(done.stdout.strip()), os.path.join(person, ".local", "state"))

    def test_the_ci_step_runs_under_it_and_removes_it(self):
        text = check_text()
        self.assertIn("  ci_user=$(ci_home)\n", text)
        self.assertIn('env -i HOME="$ci_user" ', text)
        self.assertIn("""trap 'rm -rf "$scratch" ${ci_user:+"$ci_user"}' EXIT""", text)
        self.assertNotRegex(text, r'(?<![A-Z_])HOME="\$scratch')

    def test_a_home_in_a_temporary_folder_is_what_the_two_tests_took_for_scratch(self):
        """The guard on the fix: the engine's own rule reads a record under a HOME in /tmp as scratch, and one under
        a HOME in the state folder as real."""
        from vitruvian import runs

        with mock.patch.dict(os.environ, {"TMPDIR": "/tmp"}), mock.patch("tempfile.tempdir", None):
            self.assertTrue(runs._scratch("/tmp/vitruvian-check-abc123/ci-user/.local/share/vitruvian"))
            state = os.path.join(os.path.expanduser("~"), ".local", "state")
            if not state.startswith(("/tmp/", "/var/tmp/", "/dev/shm/")):
                self.assertFalse(
                    runs._scratch(os.path.join(state, "vitruvian-ci-home-abc123", ".local", "share", "vitruvian"))
                )


class PinnedTest(unittest.TestCase):
    TOOL = os.path.join(TOOLS, "pinned.py")

    def run_pinned(self, cpus, *command):
        return subprocess.run(
            ["/usr/bin/python3", "-I", "-B", self.TOOL, cpus, *command], capture_output=True, text=True
        )

    def test_on_cpus_the_kernel_allows_the_command_runs_on_them(self):
        mine = sorted(os.sched_getaffinity(0))[0]
        done = self.run_pinned(str(mine), "/usr/bin/python3", "-c", "import os; print(sorted(os.sched_getaffinity(0)))")
        self.assertEqual((done.returncode, done.stdout.strip(), done.stderr), (0, f"[{mine}]", ""))

    def test_on_cpus_the_kernel_refuses_it_runs_all_the_same_and_says_so(self):
        """4000-4003 stand for the eight the power daemon parked: taskset dies there before the command starts."""
        done = self.run_pinned("4000-4003", "/usr/bin/python3", "-c", "import os; print(len(os.sched_getaffinity(0)))")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertGreaterEqual(int(done.stdout), 1)
        self.assertIn("CPUs 4000-4003 refused", done.stderr)
        self.assertIn("runs unpinned", done.stderr)
        told = self.run_pinned("4000", "/usr/bin/python3", "-c", "import os; print(os.environ['VITRUVIAN_UNPINNED'])")
        self.assertEqual(told.stdout.strip(), "4000", "the budget's measure is told it is of other CPUs")
        taskset = subprocess.run(["taskset", "-c", "4000-4003", "true"], capture_output=True, text=True)
        self.assertNotEqual(taskset.returncode, 0, "the fault this stands in for")

    def test_the_command_s_own_exit_code_is_the_run_s(self):
        self.assertEqual(self.run_pinned("4000", "/usr/bin/python3", "-c", "raise SystemExit(3)").returncode, 3)

    def test_a_list_as_taskset_takes_it(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("pinned", self.TOOL)
        pinned = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pinned)
        self.assertEqual(pinned.cpus("0-3"), {0, 1, 2, 3})
        self.assertEqual(pinned.cpus("4,6,8-11"), {4, 6, 8, 9, 10, 11})

    def test_check_sh_pins_through_it_and_never_tries_first(self):
        text = check_text()
        self.assertIn("newest=(/usr/bin/python3 -I -B tools/pinned.py 0-3)", text)
        self.assertIn("oldest=(/usr/bin/python3 -I -B tools/pinned.py 4-11)", text)
        self.assertNotIn("taskset", text.replace("as taskset", ""))


class QuickshellLeftTest(unittest.TestCase):
    """Stand-ins named quickshell, as a real one a bench started: offscreen, on a config in the bench's folder."""

    def setUp(self):
        self.work = scratch()
        self.started = []
        self.addCleanup(self.stop_all)

    def stop_all(self):
        for proc in self.started:
            if proc.poll() is None:
                proc.kill()
            proc.wait()

    def stand_in(self, config, **env):
        folder = scratch()
        program = os.path.join(folder, "quickshell")
        # one process, with no child to outlive it and hold the suite's output open for its five minutes
        with open(program, "w", encoding="utf-8") as f:
            f.write("#!/usr/bin/python3 -I\nimport time\n\ntime.sleep(300)\n")
        os.chmod(program, 0o755)
        full = {"PATH": os.environ["PATH"], **env}
        quiet = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
        proc = subprocess.Popen([program, "--no-color", "-p", config], env=full, start_new_session=True, **quiet)
        self.started.append(proc)
        # until its exec, a child's name is its parent's
        self.assertTrue(helpers.wait_for(lambda: self.comm(proc.pid) == "quickshell"))
        return proc

    def comm(self, pid):
        try:
            with open(f"/proc/{pid}/comm", encoding="utf-8") as f:
                return f.read().strip()
        except OSError:
            return ""

    def gone(self, proc):
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            return False
        return True

    def alive(self, proc):
        time.sleep(0.2)
        return proc.poll() is None

    def test_a_bench_s_cleanup_ends_one_on_its_own_config_and_no_other(self):
        ours = self.stand_in(os.path.join(self.work, "cfg", "shell.qml"), QT_QPA_PLATFORM="offscreen")
        other = self.stand_in(os.path.join(scratch(), "cfg", "shell.qml"), QT_QPA_PLATFORM="offscreen")
        live = self.stand_in(os.path.join(self.work, "cfg", "shell.qml"))
        done = subprocess.run([os.path.join(TOOLS, "qs-cleanup.sh"), self.work], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(self.gone(ours))
        self.assertEqual(ours.returncode, -signal.SIGKILL)
        self.assertTrue(self.alive(other), "another bench's")
        self.assertTrue(self.alive(live), "one that is on screen is no bench's")

    def test_the_check_finds_one_that_carries_its_mark_and_ends_it(self):
        mark = "VITRUVIAN_CHECK=" + self.work
        left = self.stand_in("/elsewhere/cfg/shell.qml", QT_QPA_PLATFORM="offscreen", VITRUVIAN_CHECK=self.work)
        unmarked = self.stand_in("/elsewhere/cfg/shell.qml", QT_QPA_PLATFORM="offscreen")
        on_screen = self.stand_in("/usr/share/omarchy/shell", VITRUVIAN_CHECK=self.work)
        tool = os.path.join(TOOLS, "qs-left.sh")
        seen = subprocess.run([tool, mark], capture_output=True, text=True)
        self.assertEqual(seen.returncode, 1)
        self.assertIn(f"offscreen Quickshell left running: pid {left.pid} ", seen.stdout)
        self.assertEqual(seen.stdout.count("left running"), 1)
        self.assertTrue(self.alive(left), "a look alone ends nothing")
        stopped = subprocess.run([tool, mark, "--stop"], capture_output=True, text=True)
        self.assertEqual(stopped.returncode, 1, "one was left: the check fails")
        self.assertTrue(self.gone(left))
        self.assertTrue(self.alive(unmarked))
        self.assertTrue(self.alive(on_screen), "the live shell is offscreen nowhere")
        self.assertEqual(subprocess.run([tool, mark, "--stop"], capture_output=True).returncode, 0)

    def test_check_sh_marks_what_it_starts_and_looks_at_the_end(self):
        text = check_text()
        self.assertIn("VITRUVIAN_CHECK=$scratch\n", text)
        self.assertIn('\ntools/qs-left.sh "VITRUVIAN_CHECK=$scratch" --stop\n', text)
        self.assertLess(text.index("step validate"), text.index("step no offscreen Quickshell left"))


if __name__ == "__main__":
    unittest.main()
