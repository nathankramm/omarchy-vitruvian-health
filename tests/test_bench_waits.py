"""D468 (round 54; R53-2): every offscreen bench waits on the window, never on the clock.

Round 53's final check ran beside another project's mutation run, and the check-in bench read the window after
fixed waits a busy machine outran (R53-1, D464). Eight more benches still started 3.5 s after the shell and stepped on
fixed waits, and a ninth, the wrap bench, read its view 8 s after it. They share one rig now (tools/bench-rig.sh): a
bench starts once the window is up and its first card read, and each step waits until no engine run is alive and no
card is due. With every engine run made 4 s slower, the first card comes after the old benches had read the window and
gone."""

import os
import re
import shutil
import subprocess
import tempfile
import unittest

import helpers
from test_seamless import HAS_SHELL, NEEDS, sample

TOOLS = os.path.join(helpers.REPO, "tools")
BENCHES = ("add", "gear", "health", "ipc", "link", "plan-pdf", "records", "reference", "scroll", "wrap")
SETTLED = (*BENCHES, "checkin", "journey")


def text(name):
    with open(os.path.join(TOOLS, name), encoding="utf-8") as f:
        return f.read()


class NoFixedTimeTest(unittest.TestCase):
    def test_each_bench_starts_and_steps_through_the_shared_rig(self):
        for bench in BENCHES:
            with self.subTest(bench=bench):
                script = text(f"{bench}-bench.sh")
                self.assertIn("\nsource tools/bench-rig.sh\n", script)
                self.assertIn('\nrig_engine "$work"\n', script)
                self.assertIn("\n    // @RIG@\n", script)
                self.assertIn('\nrig_waits "$work/cfg/shell.qml" "$work"\nrig_watch "$work"\n', script)
                self.assertIn("\nrig_unwatch\n", script)
                self.assertIn("Component.onCompleted: rig.whenUp(function () {", script)
                # no start on a fixed time, and no wait of its own that the rig's doesn't hold
                self.assertNotIn("interval: 3500", script)
                self.assertNotIn("function later(", script)

    def test_no_bench_of_any_kind_starts_on_a_fixed_time(self):
        """Every bench in tools/, the next one written too: a start timer of seconds is a fixed wait."""
        names = sorted(n for n in os.listdir(TOOLS) if n.endswith("-bench.sh"))
        self.assertEqual(sorted(f"{b}-bench.sh" for b in SETTLED), sorted(names))
        for name in names:
            starts = re.findall(r"interval: (\d+); running: true", text(name))
            with self.subTest(bench=name):
                # the journeys' floor of 2.5 s and the check-in's of 3.5 s only start their wait for the window (D461,
                # D464): each then waits until it is up and settled
                allowed = {"journey-bench.sh": ["2500"], "checkin-bench.sh": ["3500"]}.get(name, [])
                self.assertEqual(starts, allowed)
                if allowed:
                    self.assertRegex(
                        text(name), r"rig\.findWindow\(\)[^\n]*rig\.settled\(\)|rig\.win && rig\.settled\(\)"
                    )

    def test_the_rig_s_timer_goes_only_once_its_step_is_back(self):
        """A step that clicks with a delay turns the event loop inside the timer's own handler: destroyed first, the
        timer was deleted under its signal and Quickshell crashed (the link and the plan PDF benches, SIGSEGV)."""
        rig = text("bench-rig.sh")
        self.assertIn("t.triggered.connect(function () { then(); t.destroy(); }); t.start(); }", rig)
        self.assertNotIn("t.destroy(); then();", rig)

    def test_the_waits_go_only_where_a_bench_marks_them(self):
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        page = os.path.join(folder, "shell.qml")
        with open(page, "w", encoding="utf-8") as f:
            f.write("ShellRoot {\n    id: rig\n}\n")
        script = f'source {os.path.join(TOOLS, "bench-rig.sh")}; rig_waits "$1" "$2"'
        done = subprocess.run(["bash", "-c", script, "_", page, folder], capture_output=True, text=True)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("no // @RIG@ line", done.stderr)
        with open(page, "w", encoding="utf-8") as f:
            f.write("ShellRoot {\n    id: rig\n    // @RIG@\n}\n")
        done = subprocess.run(["bash", "-c", script, "_", page, folder], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(page, encoding="utf-8") as f:
            waits = f.read()
        self.assertIn(f'path: "{folder}/', waits)
        for name in ("pause", "liveRuns", "settled", "whenSettled", "later", "whenUp"):
            self.assertIn(f"    function {name}(", waits)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class SlowEngineTest(unittest.TestCase):
    """Every engine run 4 s slower, so the window's first card comes after 3.5 s: a bench that read the window on a
    fixed time found it empty."""

    @classmethod
    def setUpClass(cls):
        cls.sample = sample("--overflow")
        cls.env = dict(os.environ, BENCH_ENGINE_DELAY="4")

    def bench(self, name, *args):
        done = subprocess.run(
            [os.path.join(TOOLS, name), self.sample, *args], capture_output=True, text=True, env=self.env, timeout=900
        )
        self.assertEqual(done.returncode, 0, done.stderr[-600:])
        return dict(line.split("=", 1) for line in done.stdout.splitlines() if "=" in line)

    def test_health_reads_its_rows(self):
        said = self.bench("health-bench.sh")
        self.assertGreater(int(said["rows"]), 10, said)
        self.assertGreater(int(said["heads"]), 0, said)
        self.assertNotIn("miss", said)

    def test_add_s_links_are_there_and_its_steps_wait(self):
        said = self.bench("add-bench.sh")
        self.assertEqual(said.get("open_match_card"), "true", said)
        self.assertEqual((said.get("reference_view"), said.get("back_view")), ("reference", "add"), said)
        self.assertNotIn("miss", said)

    def test_the_slow_engine_is_slow(self):
        """The guard on the guard: the delay reaches the engine the window runs."""
        work = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        os.makedirs(os.path.join(work, "cfg", "plugin"))
        shutil.copytree(os.path.join(helpers.REPO, "bin"), os.path.join(work, "cfg", "plugin", "bin"))
        script = f'source {os.path.join(TOOLS, "bench-rig.sh")}; rig_engine "$1"'
        subprocess.run(["bash", "-c", script, "_", work], check=True)
        with open(os.path.join(work, "cfg", "plugin", "bin", "vitruvian"), encoding="utf-8") as f:
            self.assertIn('sleep "${BENCH_ENGINE_DELAY:-0}"', f.read())


if __name__ == "__main__":
    unittest.main()
