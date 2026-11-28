"""Two Adds started together launch one agent (round 30, D1-10). Each passed the check that no Add was waiting before
either wrote its request, so both launched and the first's answer was checked against the second's request. The
check is made again under the folder's lock as the request is written: one starts, the other is told to wait. Every
document is synthetic."""

import concurrent.futures
import os
import tempfile
import unittest

import helpers
import scenarios


def note(text):
    path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "note.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


class TogetherTest(unittest.TestCase):
    def test_one_starts_and_one_waits(self):
        for attempt in range(3):
            with self.subTest(attempt=attempt):
                home = helpers.new_home()
                helpers.write_index(home, scenarios.height_only())
                docs = [note("LDL 104 mg/dL on Oct 1"), note("HDL 52 mg/dL on Oct 1")]
                with concurrent.futures.ThreadPoolExecutor(2) as pool:
                    got = list(pool.map(helpers.run, [home, home], ["add", "add"], docs))
                self.assertEqual(sorted(code for _, code in got), [0, 1], got)


if __name__ == "__main__":
    unittest.main()
