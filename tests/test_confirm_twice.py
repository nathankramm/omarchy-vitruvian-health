"""Two Confirms at once save a row once (round 30, B-8). Each read the record before either saved, so a fast second
click, or the window and a terminal together, saved the same row twice. The record is read and the rows saved under
the folder's one lock. Every value is synthetic.

Round 57 (item 22): one of eight at once exited 3 on GitHub's Python 3.15. A Confirm looked for its Review before the
lock and archived it after: one that waited read a Review the first had just archived, and said "This document could
not be read. Discard it and add it again.", or found proposal.json gone between its look and its read and failed. Now
the look, the read, the save and the archive are one step under the lock, and a Confirm that waited says plainly that
nothing waits."""

import concurrent.futures
import json
import os
import subprocess
import unittest

import helpers
from test_intake_rewrite import REWRITTEN, index, saved_then
from vitruvian.verbs_add import NOT_WAITING

SAVED = "Saved 1 value to your record."


def approve(home, rid):
    """One Confirm of row 1, its own process: (exit code, what it says), whatever the code."""
    engine = os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian")
    proc = subprocess.run(
        [engine, "approve", rid, "1"], capture_output=True, text=True, env=helpers.engine_env(home), timeout=300
    )
    try:
        out = json.loads(proc.stdout)
    except ValueError:
        out = {"error": f"not JSON: {proc.stdout!r} {proc.stderr!r}"}
    return proc.returncode, out.get("text") if out.get("ok") else out.get("error")


class TwiceTest(unittest.TestCase):
    def test_a_row_is_saved_once(self):
        """A value the agent rewrote waits for Confirm; eight at once save it once beside the first: one says it saved
        it and seven that nothing waits, each in plain words."""
        for attempt in range(3):
            with self.subTest(attempt=attempt):
                home, rid, _ = saved_then(REWRITTEN)
                with concurrent.futures.ThreadPoolExecutor(8) as pool:
                    said = list(pool.map(approve, [home] * 8, [rid] * 8))
                ldl = [e["value"] for e in index(home) if e.get("metric") == "ldl_c"]
                self.assertEqual(ldl, [104, 140])
                self.assertEqual(sorted(said), [(0, SAVED)] + [(1, NOT_WAITING)] * 7)

    def test_a_confirm_that_waited_finds_the_review_ended(self):
        """Two Confirms both started while the lock was held, so each looked before either saved: the one that gets the
        lock second finds the Review the first archived, and says nothing waits, never that the document can't be
        read (round 57, item 22)."""
        import fcntl

        from vitruvian.store import Store

        home, rid, _ = saved_then(REWRITTEN)
        lock = Store(home).p(".lock")
        fd = os.open(lock, os.O_RDWR | os.O_CREAT, 0o600)
        fcntl.flock(fd, fcntl.LOCK_EX)
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            runs = [pool.submit(approve, home, rid) for _ in range(2)]
            waits = helpers.waiting_on_lock(lock, waiters=2)
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)
            said = sorted(r.result() for r in runs)
        self.assertTrue(waits, "the two Confirms never both waited on the lock")
        self.assertEqual(said, [(0, SAVED), (1, NOT_WAITING)])
        self.assertEqual([e["value"] for e in index(home) if e.get("metric") == "ldl_c"], [104, 140])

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
