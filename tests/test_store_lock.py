"""Two writers never lose values (round 25, review #7): every read-and-replace of the index and its side files takes
one lock on the data folder. Before, two parallel loops of 40 weigh-ins kept 74, 80 and 67 of 80, and six threads
appending 150 lines each kept 159 of 900."""

import json
import os
import threading
import unittest

import helpers
from vitruvian import store

WRITERS = 6
EACH = 150


class TwoWritersTest(unittest.TestCase):
    def test_every_line_is_kept(self):
        home = helpers.new_home()
        os.makedirs(home, exist_ok=True)

        def write(n):
            s = store.Store(home)
            for i in range(EACH):
                s.append_index([{"id": f"{n}-{i}", "metric": "weight", "value": 80.0, "date": "2026-10-30"}])

        threads = [threading.Thread(target=write, args=(n,)) for n in range(WRITERS)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(store.Store(home).read_index()[0]), WRITERS * EACH)

    def test_two_fixes_at_once_both_stay(self):
        home = helpers.new_home()
        os.makedirs(home, exist_ok=True)

        def fix(n):
            s = store.Store(home)
            for i in range(60):
                s.update_json("fixes.json", lambda d, n=n, i=i: {**(d or {}), f"{n}-{i}": {}})

        threads = [threading.Thread(target=fix, args=(n,)) for n in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(store.Store(home).read_json("fixes.json")), 240)

    def test_the_lock_is_a_known_file(self):
        """Delete everything removes it with the rest: only Vitruvian's own files."""
        self.assertIn(store.LOCK, store.KNOWN_FILES)

    def test_reading_never_makes_the_lock(self):
        home = helpers.new_home()
        helpers.run(home, "card")
        self.assertFalse(os.path.exists(os.path.join(home, store.LOCK)))

    def test_a_weigh_in_still_saves(self):
        home = helpers.new_home()
        helpers.run(home, "details-save", json.dumps({"birth_year": "1990", "height": {"text": "180 cm"}}))
        out, code = helpers.run(home, "--units", "metric", "log-weight", "80", "kg", "--confirm")
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
