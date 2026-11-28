"""A run id is never a path (round 28, review B10): "forget ../details" deleted details.json."""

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


class RunIdTest(unittest.TestCase):
    def test_forget_never_takes_a_path(self):
        h = home()
        helpers.run(h, "details-save", '{"birth_year": "1985"}')
        out, code = helpers.run(h, "forget", "../details", check=False)
        self.assertNotEqual(out.get("forgotten"), 1, out)
        self.assertTrue(os.path.exists(os.path.join(h, "details.json")))


if __name__ == "__main__":
    unittest.main()
