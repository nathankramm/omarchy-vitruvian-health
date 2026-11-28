"""An Apple Health export in any layout (round 28, review #16): <HealthData is recognized at any depth in the zip, so
an export.xml at the zip's root, or under a backup folder beside export_cda.xml, goes to Vitruvian's own importer and
is never unpacked for the agent, clinical records included. Every export is synthetic."""

import os
import tempfile
import unittest
import zipfile

import helpers
import scenarios
from test_apple_health import EXPORT_DAY, entries, rec, run_import
from vitruvian import apple_health

WEIGHT = rec("HKQuantityTypeIdentifierBodyMass", "90", "2026-10-20 07:00:00 -0500", unit="kg")


def export_xml():
    return "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            "<!DOCTYPE HealthData [<!ELEMENT HealthData ANY>]>",
            '<HealthData locale="en_US">',
            f' <ExportDate value="{EXPORT_DAY}"/>',
            " " + WEIGHT,
            "</HealthData>",
        ]
    )


def zip_of(members):
    path = os.path.join(tempfile.mkdtemp(prefix="ah-", dir=os.environ["VITRUVIAN_HOME"]), "health.zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in members.items():
            z.writestr(name, data)
    return path


LAYOUTS = {
    "at the root": {"export.xml": export_xml(), "export_cda.xml": "<ClinicalDocument/>"},
    "under a backup folder": {
        "backup/apple_health_export/export.xml": export_xml(),
        "backup/apple_health_export/export_cda.xml": "<ClinicalDocument/>",
    },
}


class AnyLayoutTest(unittest.TestCase):
    def test_each_layout_is_an_export(self):
        for name, members in LAYOUTS.items():
            with self.subTest(layout=name):
                self.assertTrue(apple_health.is_export(zip_of(members)))

    def test_each_goes_to_the_importer_never_the_agent(self):
        for name, members in LAYOUTS.items():
            with self.subTest(layout=name):
                home = helpers.new_home()
                helpers.write_index(home, scenarios.mockup())
                out, code = helpers.run(home, "add", zip_of(members))
                self.assertEqual((code, out.get("kind")), (0, "import"), out)
                self.assertFalse(os.path.exists(os.path.join(home, "request.json")))
                self.assertFalse(
                    os.path.isdir(os.path.join(home, "unpacked")) and os.listdir(os.path.join(home, "unpacked"))
                )

    def test_each_imports(self):
        for name, members in LAYOUTS.items():
            with self.subTest(layout=name):
                home = helpers.new_home()
                helpers.write_index(home, scenarios.mockup())
                out, code = run_import(home, zip_of(members))
                self.assertEqual(code, 0, out)
                self.assertTrue(any(e["value"] == 90.0 for e in entries(home, "weight")))

    def test_a_clinical_document_alone_is_no_export(self):
        self.assertFalse(apple_health.is_export(zip_of({"export_cda.xml": "<ClinicalDocument/>"})))


if __name__ == "__main__":
    unittest.main()
