"""The copy sweep reads the record once (round 33, D1-10). Every card swept the stored copies, and each copy older than
a day re-read the whole record: 5,505 values and 40 documents took 0.69 s a card against 0.18 s. The record is read
once a sweep, and what each copy is kept for is the same. Every value is synthetic."""

import os
import time
import unittest
from unittest import mock

import helpers
import scenarios
from vitruvian import verbs_add
from vitruvian.store import Store


class OnceTest(unittest.TestCase):
    def test_one_read_for_many_copies(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        st = Store(home)
        old = time.time() - 3 * 86400
        for n in range(6):
            _, rel = st.save_text_doc(f"BP 12{n}/80 this morning")
            os.utime(st.p(rel), (old, old))
        with mock.patch.object(Store, "read_index", wraps=st.read_index, autospec=False) as reads:
            gone_now = verbs_add.sweep_copies(st)
        self.assertEqual(gone_now, 6)
        self.assertEqual(reads.call_count, 1)


if __name__ == "__main__":
    unittest.main()
