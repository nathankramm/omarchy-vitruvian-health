"""Imports that never break (round 26, item 6, D243; review #24, D6–D10): a non-English iPhone's export, a zip with no
newlines, Health Connect's temporary database, one bad row, a file name in any encoding, several files dropped at
once. Every file here is synthetic."""

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile

import helpers
import scenarios
import test_apple_health as ah
import test_health_connect as thc
from vitruvian import health_connect, store, unzip

HEALTH_DATA = (
    '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE HealthData [<!ELEMENT HealthData ANY>]>\n'
    '<HealthData locale="de_DE">\n <ExportDate value="2026-10-30 08:00:00 -0500"/>\n{}\n</HealthData>\n'
)


def folder():
    return tempfile.mkdtemp(prefix="nb-", dir=os.environ["VITRUVIAN_HOME"])


def weight(day, kg):
    return ah.rec(ah.HK + "BodyMass", str(kg), f"2026-10-{day} 07:00:00 -0500", unit="kg")


class NonEnglishIphoneTest(unittest.TestCase):
    """Recognized by <HealthData in any apple_health_export/*.xml, whatever the file is called (review #24)."""

    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def export(self, member, body):
        path = os.path.join(folder(), "Export.zip")
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("apple_health_export/export_cda.xml", "<ClinicalDocument/>")
            z.writestr(member, body)
        return path

    def test_exportieren_xml(self):
        path = self.export("apple_health_export/Exportieren.xml", HEALTH_DATA.format(weight(20, 95)))
        out, _ = helpers.run(self.home, "add", path)
        self.assertEqual((out.get("kind"), out.get("name")), ("import", "Apple Health"), out)
        done, code = helpers.run(self.home, "import-apple-health", path)
        self.assertEqual((code, done["added"]), (0, 1), done)

    def test_a_clinical_document_alone_is_not_an_export(self):
        path = self.export("apple_health_export/other.xml", "<ClinicalDocument/>")
        out, _ = helpers.run(self.home, "add", path, check=False)
        self.assertNotEqual(out.get("kind"), "import", out)


class NoNewlinesTest(unittest.TestCase):
    def _peak_kb(self, home, path):
        probe = (
            "import resource, subprocess, sys\n"
            "subprocess.run(sys.argv[1:], stdout=subprocess.DEVNULL)\n"
            "print(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)\n"
        )
        bin_path = os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian")
        env = helpers.engine_env(home)
        run = subprocess.run(
            [sys.executable, "-c", probe, bin_path, "import-apple-health", path],
            capture_output=True,
            text=True,
            env=env,
            check=True,
            timeout=300,
        )
        return int(run.stdout)

    def _export(self, middle, times):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        path = os.path.join(folder(), "export.zip")
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            with z.open("apple_health_export/export.xml", "w", force_zip64=True) as f:
                f.write(b'<?xml version="1.0" encoding="UTF-8"?><HealthData locale="en_US">')
                for _ in range(times):
                    f.write(middle)
                f.write((weight(20, 95) + "</HealthData>\n").encode())
        return home, path

    def _apple(self, home):
        got, _ = store.Store(home).read_index()
        return [e["metric"] for e in got if e["source"] == "apple_health"]

    def test_memory_stays_flat(self):
        """40 MB of records on one line: the import stays under 150 MB and reads them all."""
        summary = b'<ActivitySummary dateComponents="2026-10-01" activeEnergyBurned="0"/>'
        home, path = self._export(summary * 15_000, 40)
        self.assertLess(self._peak_kb(home, path), 150 * 1024)
        self.assertEqual(self._apple(home), ["weight"])

    def test_spaces_on_one_line_are_padding(self):
        """400 MB of spaces on one line, from a zip under 1 MB: it took 1.2 GB, and then read for as long as its author
        liked (round 38, D2-8). It is refused as padding now, and memory stays flat."""
        home, path = self._export(b" " * (1 << 20), 400)
        self.assertLess(self._peak_kb(home, path), 150 * 1024)
        self.assertEqual(self._apple(home), [])


class HealthConnectDatabaseTest(unittest.TestCase):
    """Its temporary database sits in the data folder's unpacked/, has a size cap, and goes even after a kill."""

    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.height_only())

    def export(self):
        e = thc.hcf.Export()
        e.weight(thc.at(28, 7), 95000.0, e.app("com.example.scale", "Scale App"))
        return thc.write(e)

    def test_it_unpacks_into_the_data_folder_and_goes(self):
        out, code = thc.run_import(self.home, self.export())
        self.assertEqual((code, out.get("added")), (0, 1), out)
        self.assertFalse(os.path.exists(os.path.join(self.home, unzip.FOLDER)))

    def test_the_copy_is_made_in_the_data_folder(self):
        seen = []
        real = health_connect._open

        def opened(db_path, *rest):
            seen.append(db_path)
            return real(db_path, *rest)

        health_connect._open = opened
        try:
            health_connect.parse(self.export(), None, store.Store(self.home))
        finally:
            health_connect._open = real
        self.assertTrue(seen[0].startswith(os.path.join(self.home, unzip.FOLDER, "zip-")), seen)

    def test_a_database_over_the_cap_is_refused(self):
        path = self.export()
        old = health_connect.MAX_DB
        health_connect.MAX_DB = 1000
        try:
            with self.assertRaises(health_connect.NotAnExport) as caught:
                health_connect.parse(path, None, store.Store(self.home))
        finally:
            health_connect.MAX_DB = old
        self.assertIn("larger than", str(caught.exception))
        self.assertFalse(os.path.exists(os.path.join(self.home, unzip.FOLDER)))

    def test_a_killed_imports_copy_is_swept(self):
        parent = os.path.join(self.home, unzip.FOLDER)
        stale = os.path.join(parent, "zip-abcd1234")
        os.makedirs(stale)
        with open(os.path.join(stale, "health_connect_export.db"), "wb") as f:
            f.write(b"SQLite format 3\x00")
        old = time.time() - 20 * 60
        os.utime(stale, (old, old))
        helpers.run(self.home, "card")
        self.assertFalse(os.path.exists(stale))

    def test_nothing_is_swept_while_an_import_runs(self):
        parent = os.path.join(self.home, unzip.FOLDER)
        working = os.path.join(parent, "zip-work1234")
        os.makedirs(working)
        old = time.time() - 20 * 60
        os.utime(working, (old, old))
        store.Store(self.home).write_json("status.json", {"state": "running", "message": "Importing"})
        helpers.run(self.home, "card")
        self.assertTrue(os.path.isdir(working))

    def test_a_scratch_folder_in_use_stays(self):
        """An Add's zip, waiting for its agent, keeps its folder however old it is."""
        parent = os.path.join(self.home, unzip.FOLDER)
        mine = os.path.join(parent, "zip-inuse123")
        os.makedirs(mine)
        req = {"format": 1, "kind": "add", "request_id": "01TEST", "unpacked": mine, "watch": False}
        store.Store(self.home).write_json("request.json", req)
        old = time.time() - 20 * 60
        os.utime(mine, (old, old))
        os.utime(os.path.join(self.home, "request.json"), (time.time() - 60, time.time() - 60))
        helpers.run(self.home, "card")
        self.assertTrue(os.path.isdir(mine))


class BadRowTest(unittest.TestCase):
    def test_a_zone_offset_over_24_hours_is_skipped_and_counted(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        e = thc.hcf.Export()
        scale = e.app("com.example.scale", "Scale App")
        e.weight(thc.at(27, 7), 95000.0, scale)
        e.weight(thc.at(28, 7), 95500.0, scale)
        path = e.write(
            thc.zip_path(), thc.MADE, ["UPDATE weight_record_table SET zone_offset = 90000 WHERE weight = 95000.0"]
        )
        out, code = thc.run_import(home, path)
        self.assertEqual((code, out.get("added")), (0, 1), out)
        self.assertEqual(out["reasons"].get("a bad time zone"), 1, out)


class FileNameTest(unittest.TestCase):
    def test_a_name_in_another_encoding_never_empties_the_list(self):
        downloads = folder()
        with open(os.path.join(downloads, "lab.pdf"), "wb") as f:
            f.write(b"%PDF-1.4\n")
        fd = os.open(os.path.join(os.fsencode(downloads), b"caf\xe9.pdf"), os.O_WRONLY | os.O_CREAT, 0o600)
        os.close(fd)
        try:
            out, code = helpers.run(helpers.new_home(), "recent-docs", env={"VITRUVIAN_DOWNLOADS": downloads})
        except UnicodeDecodeError:
            self.fail("the name went out as it is, and the list with it")
        self.assertEqual(code, 0, out)
        self.assertEqual([d["name"] for d in out["docs"]], ["lab.pdf"])
        self.assertEqual(
            out["unlisted"], "1 file isn't listed: its name isn't text Vitruvian can read. Rename it to add it."
        )


class DropSeveralTest(unittest.TestCase):
    """Several files dropped at once: all of them are added, or the window says which weren't (review D10)."""

    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.mockup())
        self.dir = folder()

    def file(self, name, data=b"x"):
        path = os.path.join(self.dir, name)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def test_documents_go_together_and_the_rest_says_why(self):
        paths = [self.file("lab.pdf", b"%PDF-1.4\n"), self.file("visit.txt", b"BP 128/82"), self.file("scan.tiff")]
        out, code = helpers.run(self.home, "add-many", *paths)
        self.assertEqual((code, out["kind"]), (0, "add"), out)
        with open(os.path.join(self.home, "request.json"), encoding="utf-8") as f:
            req = json.load(f)
        # under the names every dropped file gets (round 37, R24-D2)
        self.assertEqual(sorted(req["files"]), ["document 1.pdf", "document 2.txt"])
        self.assertEqual(out["not_added"], [{"name": "scan.tiff", "why": "Vitruvian can't read that file type"}])
        self.assertEqual(out["text"], "Not added: scan.tiff (Vitruvian can't read that file type).")

    def test_an_export_imports_beside_the_documents(self):
        apple = ah.make_zip([weight(20, 95)])
        out, _ = helpers.run(self.home, "add-many", self.file("lab.pdf", b"%PDF-1.4\n"), apple)
        self.assertEqual(out["kind"], "add", out)
        self.assertEqual(out["import"]["name"], "Apple Health", out)
        self.assertEqual(out["not_added"], [])

    def test_one_import_at_a_time(self):
        first = ah.make_zip([weight(20, 95)])
        second = os.path.join(self.dir, "export (2).zip")
        os.replace(ah.make_zip([weight(21, 96)]), second)
        out, _ = helpers.run(self.home, "add-many", first, second)
        self.assertEqual(out["kind"], "import", out)
        self.assertEqual(
            out["not_added"], [{"name": "export (2).zip", "why": "one import at a time: add it when this one finishes"}]
        )

    def test_one_file_is_a_plain_add(self):
        out, _ = helpers.run(self.home, "add-many", self.file("lab.pdf", b"%PDF-1.4\n"))
        self.assertEqual(out["kind"], "add", out)
        with open(os.path.join(self.home, "request.json"), encoding="utf-8") as f:
            self.assertNotIn("files", json.load(f))

    def test_the_window_sends_every_dropped_file(self):
        with open(os.path.join(helpers.REPO, "qml", "Panel.qml"), encoding="utf-8") as f:
            qml = f.read()
        drop = qml[qml.index("DropArea {") :]
        drop = drop[: drop.index("\n            }\n")]
        self.assertIn("drop.urls.map(", drop)
        self.assertNotIn("drop.urls[0]", drop)


if __name__ == "__main__":
    unittest.main()
