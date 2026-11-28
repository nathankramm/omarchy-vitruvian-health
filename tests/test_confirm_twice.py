"""Two Confirms at once save a row once (round 30, B-8). Each read the record before either saved, so a fast second
click, or the window and a terminal together, saved the same row twice. The record is read and the rows saved under
the folder's one lock. Every value is synthetic."""

import concurrent.futures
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
        """The read and the save are one step under the lock: a Confirm started while the lock is held waits for it."""
        import threading
        import time

        from vitruvian.store import Store

        home, rid, _ = saved_then(REWRITTEN)
        held = threading.Event()

        def hold():
            with Store(home).locked():
                held.set()
                time.sleep(1.5)

        holder = threading.Thread(target=hold)
        holder.start()
        held.wait()
        started = time.monotonic()
        out, code = helpers.run(home, "approve", rid, "1")
        waited = time.monotonic() - started
        holder.join()
        self.assertEqual(code, 0, out)
        self.assertGreater(waited, 1.2)


if __name__ == "__main__":
    unittest.main()
