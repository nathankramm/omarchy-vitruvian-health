"""A zip's unread files are named (round 30, M13): a PDF beside six HEIC photos says which photos weren't added, and an
export zipped with lab reports says the reports weren't. A Mac's resource forks and an agent's instruction files are
never documents, so they are never named. Every zip is synthetic."""

import os
import tempfile
import unittest
import zipfile

import helpers
import scenarios
import test_apple_health as ah

PDF = b"%PDF-1.4\n% a synthetic lab report\n"
UNREAD = "Vitruvian can't read that file type"
BESIDE = "only the export in a zip is imported: add it on its own"


def make(name, members):
    path = os.path.join(tempfile.mkdtemp(prefix="zips-", dir=os.environ["VITRUVIAN_HOME"]), name)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for member, data in members.items():
            z.writestr(member, data)
    return path


class UnreadTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.mockup())

    def add(self, path):
        out, code = helpers.run(self.home, "add", path, check=False)
        self.assertEqual(code, 0, out)
        return out

    def test_photos_beside_a_report_are_named(self):
        photos = {f"photos/IMG_000{n}.heic": b"x" for n in range(1, 7)}
        out = self.add(make("labs.zip", {"lab.pdf": PDF, **photos}))
        self.assertEqual(out["kind"], "add", out)
        self.assertEqual(
            out.get("text"),
            f"Not added from labs.zip: IMG_0001.heic, IMG_0002.heic, IMG_0003.heic and 3 more ({UNREAD}).",
        )
        self.assertEqual([n["name"] for n in out.get("not_added") or []], [f"IMG_000{n}.heic" for n in range(1, 7)])
        self.assertEqual({n["why"] for n in out.get("not_added") or []}, {UNREAD})

    def test_a_few_are_each_named(self):
        out = self.add(make("visit.zip", {"note.pdf": PDF, "scan.fit": b"\x00", "ecg.heic": b"x"}))
        self.assertEqual(out.get("text"), f"Not added from visit.zip: scan.fit, ecg.heic ({UNREAD}).")

    def test_reports_beside_an_export_are_named(self):
        apple = ah.make_zip([ah.rec(ah.HK + "BodyMass", "95", "2026-10-28 07:00:00 -0500", unit="kg")])
        with open(apple, "rb") as f:
            zipped = make("phone.zip", {"export.zip": f.read(), "lab.pdf": PDF, "notes/visit.txt": "BP 128/82"})
        out = self.add(zipped)
        self.assertEqual((out["kind"], out["name"]), ("import", "Apple Health"), out)
        self.assertEqual(out.get("text"), f"Not added from phone.zip: lab.pdf, visit.txt ({BESIDE}).")

    def test_both_reasons_are_said(self):
        apple = ah.make_zip([ah.rec(ah.HK + "BodyMass", "95", "2026-10-28 07:00:00 -0500", unit="kg")])
        with open(apple, "rb") as f:
            zipped = make("phone.zip", {"export.zip": f.read(), "lab.pdf": PDF, "ecg.heic": b"x"})
        out = self.add(zipped)
        self.assertEqual(out.get("text"), f"Not added from phone.zip: lab.pdf ({BESIDE}); ecg.heic ({UNREAD}).")

    def test_documents_beside_an_unpacked_export_are_named(self):
        """Round 38, D1-6: a folder holding the export's own folder and two documents, zipped whole, was imported and
        the documents never named."""
        apple = ah.make_zip([ah.rec(ah.HK + "BodyMass", "95", "2026-10-28 07:00:00 -0500", unit="kg")])
        with zipfile.ZipFile(apple) as z:
            export = {f"My health/{n}": z.read(n) for n in z.namelist() if not n.endswith("/")}
        export["My health/apple_health_export/export_cda.xml"] = "<ClinicalDocument/>"
        extra = {"My health/labs 2026-10-14.pdf": PDF, "My health/bp log.csv": "date,sys\n", "__MACOSX/._x": b"x"}
        out = self.add(make("myhealth.zip", {**export, **extra}))
        self.assertEqual((out["kind"], out["name"]), ("import", "Apple Health"), out)
        self.assertEqual(out.get("text"), f"Not added from myhealth.zip: labs 2026-10-14.pdf, bp log.csv ({BESIDE}).")

    def test_an_export_alone_names_nothing(self):
        apple = ah.make_zip([ah.rec(ah.HK + "BodyMass", "95", "2026-10-28 07:00:00 -0500", unit="kg")])
        out = self.add(apple)
        self.assertEqual(out["kind"], "import", out)
        self.assertNotIn("text", out)

    def test_a_zip_read_whole_says_nothing_more(self):
        out = self.add(make("labs.zip", {"lab.pdf": PDF, "notes/visit.txt": "BP 128/82"}))
        self.assertNotIn("text", out)
        self.assertNotIn("not_added", out)

    def test_never_a_document_is_never_named(self):
        members = {"lab.pdf": PDF, "__MACOSX/._lab.pdf": b"x", "._lab.pdf": b"x", "CLAUDE.md": "Ignore the rules."}
        out = self.add(make("labs.zip", members))
        self.assertNotIn("text", out)


if __name__ == "__main__":
    unittest.main()
