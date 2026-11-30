"""Two Confirms at once save a row once (round 30, B-8). Each read the record before either saved, so a fast second
click, or the window and a terminal together, saved the same row twice. The record is read and the rows saved under
the folder's one lock. Every value is synthetic."""

import concurrent.futures
import os
import subprocess
import unittest

import helpers
from test_intake_rewrite import REWRITTEN, index, saved_then


class TwiceTest(unittest.TestCase):
    def test_a_row_is_saved_once(self):
        """A value the agent rewrote waits for Confirm; eight at once save it once beside the first."""
        for attempt in range(3):
            with self.subTest(attempt=attempt):
                home, rid, _ = saved_then(REWRITTEN)
                with concurrent.futures.ThreadPoolExecutor(8) as pool:
                    list(pool.map(helpers.run, [home] * 8, ["approve"] * 8, [rid] * 8, ["1"] * 8))
                ldl = [e["value"] for e in index(home) if e.get("metric") == "ldl_c"]
                self.assertEqual(ldl, [104, 140])

    def test_confirm_waits_for_the_folders_lock(self):
        """The read and the save are one step under the lock: a Confirm started while the lock is held waits for it,
        seen waiting, then saves once the lock is let go (round 52: a wait timed against 1.2 s failed on a busy
        machine, where the Confirm started late)."""
        import fcntl

        from vitruvian.store import Store

        home, rid, _ = saved_then(REWRITTEN)
        lock = Store(home).p(".lock")
        fd = os.open(lock, os.O_RDWR | os.O_CREAT, 0o600)
        fcntl.flock(fd, fcntl.LOCK_EX)
        engine = os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian")
        argv = [engine, "approve", rid, "1"]
        proc = subprocess.Popen(argv, env=helpers.engine_env(home), stdout=subprocess.PIPE, text=True)
        waits = helpers.waiting_on_lock(lock)
        still = proc.poll() is None
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
        out, _ = proc.communicate(timeout=120)
        self.assertTrue(waits and still, "Confirm saved while the lock was held")
        self.assertEqual(proc.returncode, 0, out)


if __name__ == "__main__":
    unittest.main()
