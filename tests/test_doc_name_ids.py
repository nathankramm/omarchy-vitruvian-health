"""Round 35, E-6: hospital portals name a file with a record number, and the name went verbatim into index.jsonl
(doc.name), request.json, Records and every backup, though D192 says an ID number is never in the record. A file's
name is kept without its ID, phone and email forms; a camera's or a scanner's date stamp stays. Every value is
synthetic."""

import json
import os
import shutil
import tempfile
import unittest

import helpers
import scenarios
from test_add import LAB, check, row, write_proposal
from vitruvian import unzip


class NameTest(unittest.TestCase):
    def test_an_id_leaves_the_name(self):
        for typed, kept in (
            ("Jane Public labs MRN00123456.txt", "Jane Public labs"),
            ("labs patient 4821.pdf", "labs"),
            ("results 512-555-1234.pdf", "results"),
            ("jane@example.com labs.pdf", "labs"),
            ("Kaiser12345678 lipid panel.pdf", "lipid panel"),
        ):
            with self.subTest(typed=typed):
                name = unzip.safe_name(typed)
                self.assertTrue(name.startswith(kept), name)
                for gone in ("00123456", "4821", "555", "jane@", "example", "12345678"):
                    self.assertNotIn(gone, name)

    def test_a_date_stamp_stays(self):
        for typed in ("IMG_20261110_123456.jpg", "scan 20261110.pdf", "Quest 2026-11-10.pdf", "labs-2026.pdf"):
            with self.subTest(typed=typed):
                self.assertEqual(unzip.safe_name(typed), typed)

    def test_an_id_shaped_as_a_date_after_its_label_goes(self):
        self.assertNotIn("20261110", unzip.safe_name("MRN 20261110 labs.pdf"))

    def test_the_record_keeps_no_id(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        folder = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
        doc = os.path.join(folder, "Jane Public labs MRN00123456.txt")
        shutil.copy(LAB, doc)
        out, code = helpers.run(home, "add", doc)
        self.assertEqual(code, 0, out)
        write_proposal(home, out["request_id"], [row(1, "ldl_c", "LDL-CHOLESTEROL", "104", "mg/dL")])
        out, code = check(home)
        self.assertEqual(code, 0, out)
        for name in ("index.jsonl", "request.json"):
            with open(os.path.join(home, name), encoding="utf-8") as f:
                self.assertNotIn("00123456", f.read(), name)
        with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
            docs = [json.loads(line).get("doc") for line in f]
        names = [d.get("name") for d in docs if d]
        self.assertTrue(names and all(n.startswith("Jane Public labs") for n in names), names)


if __name__ == "__main__":
    unittest.main()
