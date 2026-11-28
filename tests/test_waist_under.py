"""A waist under its ideal says so (round 28, review A8): it read "3.6 in to your ideal". Every file is synthetic."""

import os
import tempfile
import unittest
import zipfile

import helpers
import scenarios

PDF = b"%PDF-1.4\n% a synthetic lab report\n"


def folder():
    return tempfile.mkdtemp(prefix="lows-", dir=os.environ["VITRUVIAN_HOME"])


def home():
    h = helpers.new_home()
    helpers.write_index(h, scenarios.mockup())
    return h


def zipped(members, method=zipfile.ZIP_DEFLATED):
    path = os.path.join(folder(), "labs.zip")
    with zipfile.ZipFile(path, "w", method) as z:
        for name, data in members.items():
            z.writestr(name, data)
    return path


class WaistUnderTest(unittest.TestCase):
    def test_a_waist_under_its_ideal_says_under(self):
        h = helpers.new_home()
        e = scenarios.height_only() + scenarios.weights({0: 80.0, 1: 80.0, 2: 80.0})
        e += [helpers.entry("waist", 0.445 * 188 - 9, scenarios.d(1))]
        helpers.write_index(h, e)
        status = helpers.run(h, "card")[0]["quick"]["status"]
        self.assertTrue(status.endswith("under your ideal"), status)


if __name__ == "__main__":
    unittest.main()
