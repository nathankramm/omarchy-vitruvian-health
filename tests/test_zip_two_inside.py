"""Round 54 (R54-3): a zip's entries are written flat, each under "entry" and its extension (round 40, M19), and a
name already taken gets a number (round 28, review D4). No test put two zips in one: without the number, the second
was written over the first, an export its importer had not read yet. Every export is synthetic."""

import io
import json
import sys
import unittest
import zipfile

import helpers
import scenarios
import test_apple_health as ah
from test_any_zip import PDF, make, scratch_folders


def zipped(members):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as z:
        for member, body in members.items():
            z.writestr(member, body)
    return data.getvalue()


class TwoZipsInsideTest(unittest.TestCase):
    def test_an_export_keeps_its_file_when_another_zip_follows(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        with open(ah.make_zip([ah.rec(ah.HK + "BodyMass", "95", "2026-10-28 07:00:00 -0500", unit="kg")]), "rb") as f:
            export = f.read()
        both = make("phone.zip", {"export.zip": export, "papers.zip": zipped({"lab.pdf": PDF})})
        out, code = helpers.run(home, "add", both, check=False)
        self.assertEqual((code, out.get("kind"), out.get("name")), (0, "import", "Apple Health"), out)
        given = json.loads(out["environment"]["VITRUVIAN_ARGS"])
        done, code = helpers.run(home, "import-apple-health", *given, check=False)
        self.assertEqual((code, done.get("added")), (0, 1), done)
        self.assertEqual(scratch_folders(home), [])


if __name__ == "__main__":
    sys.exit(unittest.main())
