"""Remove takes out every correction of a value (round 24 B7, still open in round 27). Every file is synthetic."""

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


class TwoCorrectionsTest(unittest.TestCase):
    """Round 24 B7: a document's LDL read as 104, corrected to 105, then to 100; Remove takes all three out."""

    def test_remove_brings_no_reading_back(self):
        h = helpers.new_home()
        first = helpers.entry("ldl_c", 104.0, scenarios.d(5), "document", unit="mg/dL", proposal="P1")
        second = helpers.entry(
            "ldl_c", 105.0, scenarios.d(5), "document", unit="mg/dL", proposal="P1", supersedes=first["id"]
        )
        third = helpers.entry(
            "ldl_c", 100.0, scenarios.d(5), "document", unit="mg/dL", proposal="P1", supersedes=second["id"]
        )
        helpers.write_index(h, scenarios.height_only() + [first, second, third])
        out, code = helpers.run(h, "undo", "P1")
        self.assertEqual(code, 0, out)
        labs = {r["id"]: r for r in helpers.run(h, "card")[0]["health"]["labs"]}
        self.assertNotIn("ldl_c", labs)


if __name__ == "__main__":
    unittest.main()
