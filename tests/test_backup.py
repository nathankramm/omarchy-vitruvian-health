"""Back up and Restore from a backup (round 34, item 5). Back up writes one plain zip of Vitruvian's own lasting files
and says where; Restore checks the zip is a Vitruvian backup of a format it reads, says what it holds, asks first and
replaces the record whole, the record before it saved beside the backup. A zip with a path outside its own folders, a
link, a file Vitruvian never writes, a newer format or a file that doesn't match is refused, the record untouched. A
restore stopped before its commit leaves the old record as it was; one stopped after it is finished by the next
verb. Every value is synthetic."""

import datetime as dt
import json
import os
import shutil
import tempfile
import types
import unittest
import zipfile
from unittest import mock

import helpers
from vitruvian import backup, store
from vitruvian.store import Store

SAMPLE = os.path.join(helpers.FIXTURES, "sample")


def a_record():
    """The sample as a person's record: no SAMPLE mark, no import's status line, one typed note kept."""
    home = helpers.new_home()
    shutil.copytree(SAMPLE, home, ignore=shutil.ignore_patterns("downloads"))
    for name in ("SAMPLE", "status.json"):
        os.unlink(os.path.join(home, name))
    Store(home).save_text_doc("BP 128/82 this morning")
    return home


def files_of(home):
    """The record's own lasting files and their bytes."""
    out = {}
    for name in backup.members(Store(home)):
        with open(os.path.join(home, name), "rb") as f:
            out[name] = f.read()
    return out


def backed_up(home):
    got, code = helpers.run(home, "backup")
    assert code == 0, got
    return got["path"]


def ctx_of(home):
    now = dt.datetime(2026, 10, 30, 9, 0, tzinfo=dt.timezone(dt.timedelta(hours=-5)))
    env = dict(os.environ, VITRUVIAN_HOME=home)
    return types.SimpleNamespace(store=Store(home), env=env, today=dt.date(2026, 10, 30), now=now)


def zip_with(members, manifest=None):
    """A zip at a new path holding these (name, bytes) and, unless None, this manifest."""
    path = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "Vitruvian backup 2026-10-30.zip")
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in members:
            zf.writestr(name, data)
        if manifest is not None:
            zf.writestr(backup.MANIFEST, json.dumps(manifest))
    return path


def manifest_for(members, **over):
    import hashlib

    files = {n: hashlib.sha256(d).hexdigest() for n, d in members}
    return {"format": 1, "made": "2026-10-30T09:00:00-05:00", "values": 1, "first": "2026-10-30", "last": "2026-10-30",
            "plans": 0, "documents": 0, "files": files} | over  # fmt: skip


INDEX = (b'{"date":"2026-10-30","id":"E1","metric":"weight","recorded":"2026-10-30T09:00:00-05:00",'
         b'"source":"checkin","unit":"kg","value":80.0}\n')  # fmt: skip


class RoundTripTest(unittest.TestCase):
    def test_back_up_delete_everything_restore(self):
        home = a_record()
        before, files = helpers.run(home, "card")[0], files_of(home)
        path = backed_up(home)
        helpers.run(home, "delete-all", "--confirm", "delete")
        self.assertFalse(os.path.exists(os.path.join(home, "index.jsonl")))
        asked, code = helpers.run(home, "restore-backup", path)
        self.assertEqual(code, 0, asked)
        self.assertEqual(asked["held"], "Made Oct 30: 355 values from Aug 1 to Oct 30, 1 plan and 1 document.")
        done, code = helpers.run(home, "restore-backup", path, "--confirm", "restore")
        self.assertEqual(code, 0, done)
        # every view: the card is all the window paints
        self.assertEqual(helpers.run(home, "card")[0], before)
        self.assertEqual(files_of(home), files)

    def test_the_zip_holds_only_its_own_and_says_who_can_read_it(self):
        home = a_record()
        with open(os.path.join(home, "my-notes.txt"), "w") as f:
            f.write("not Vitruvian's")
        got, _ = helpers.run(home, "backup")
        self.assertIn("Anyone with this file can read your record.", got["text"])
        self.assertEqual(oct(os.stat(got["path"]).st_mode & 0o777), "0o600")
        with zipfile.ZipFile(got["path"]) as zf:
            names = set(zf.namelist())
        self.assertNotIn("my-notes.txt", names)
        self.assertNotIn("plan-brief.json", names)
        self.assertTrue(
            names <= {backup.MANIFEST, *backup.FILES} | {n for n in names if n.split("/")[0] in backup.DIRS}
        )

    def test_a_second_the_same_day_keeps_the_first(self):
        home = a_record()
        first, second = backed_up(home), backed_up(home)
        self.assertNotEqual(first, second)
        self.assertTrue(second.endswith("Vitruvian backup 2026-10-30 2.zip"), second)

    def test_restoring_over_a_record_keeps_it_beside(self):
        home = a_record()
        path = backed_up(home)
        helpers.write_index(home, [helpers.entry("weight", 81.0, "2026-10-29")])
        changed = files_of(home)
        done, _ = helpers.run(home, "restore-backup", path, "--confirm", "restore")
        self.assertTrue(os.path.isfile(done["before"]), done)
        self.assertEqual(os.path.dirname(done["before"]), os.path.dirname(path))
        helpers.run(home, "restore-backup", done["before"], "--confirm", "restore")
        self.assertEqual(files_of(home)["index.jsonl"], changed["index.jsonl"])

    def test_the_window_is_given_the_sentence_and_the_path_apart(self):
        """Round 50 (R49b-6): the window keeps the path whole on a line, so the answer gives it apart from its
        sentence; together they are the text, word for word."""
        home = a_record()
        path = backed_up(home)
        # the data folder under HOME, as a real one is: the path is said from "~"
        under = {"HOME": os.path.dirname(home)}
        done, _ = helpers.run(home, "restore-backup", path, "--confirm", "restore", env=under)
        whole = done.get("whole") or {}
        self.assertEqual(f"{whole.get('lead')} {whole.get('path')}", done["text"])
        self.assertTrue(whole["lead"].endswith(". Your record before it is saved as"), whole)
        # helpers.run reads a word joiner as nothing
        shown = store.shown_path(helpers.engine_env(home, env=under), done["before"]).replace("\u2060", "")
        self.assertEqual(whole["path"], shown + ".")
        self.assertTrue(whole["path"].startswith("~/vitruvian/exports/Vitruvian backup before restore "), whole)

    def test_with_no_record_before_there_is_no_path(self):
        home = helpers.new_home()
        path = backed_up(a_record())
        done, _ = helpers.run(home, "restore-backup", path, "--confirm", "restore")
        self.assertEqual((done["before"], done.get("whole", "absent")), ("", None), done)

    def test_nothing_to_back_up(self):
        got, code = helpers.run(helpers.new_home(), "backup")
        self.assertNotEqual(code, 0)
        self.assertEqual(got["error"], backup.NOTHING)


class RefusedTest(unittest.TestCase):
    def assert_refused(self, path, line):
        home = a_record()
        files = files_of(home)
        for args in ((path,), (path, "--confirm", "restore")):
            got, code = helpers.run(home, "restore-backup", *args)
            self.assertNotEqual(code, 0, got)
            self.assertEqual(got["error"], line)
        self.assertEqual(files_of(home), files)

    def test_a_path_outside_its_folders(self):
        for name in ("../index.jsonl", "/etc/cron.d/x", "docs/../../x", "plans/2026-10-30.json/../../y"):
            members = [("index.jsonl", INDEX), (name, b"x")]
            with self.subTest(name=name):
                self.assert_refused(zip_with(members, manifest_for(members)), backup.FOREIGN.format(name=name))

    def test_a_link(self):
        path = zip_with([("index.jsonl", INDEX)], manifest_for([("index.jsonl", INDEX), ("details.json", b"")]))
        info = zipfile.ZipInfo("details.json")
        info.external_attr = 0o120777 << 16
        with zipfile.ZipFile(path, "a") as zf:
            zf.writestr(info, "/home/someone/.ssh/id_ed25519")
        self.assert_refused(path, backup.LINKED.format(name="details.json"))

    def test_a_foreign_file(self):
        members = [("index.jsonl", INDEX), ("notes.txt", b"hello"), ("docs/readme.md", b"x")]
        self.assert_refused(zip_with(members, manifest_for(members)), backup.FOREIGN.format(name="notes.txt"))

    def test_a_newer_format(self):
        members = [("index.jsonl", INDEX)]
        self.assert_refused(zip_with(members, manifest_for(members, format=2)), backup.NEWER)

    def test_a_file_that_doesnt_match(self):
        members = [("index.jsonl", INDEX)]
        sums = manifest_for([("index.jsonl", INDEX.replace(b"80.0", b"60.0"))])
        self.assert_refused(zip_with(members, sums), backup.DAMAGED)

    def test_no_manifest_and_no_zip(self):
        self.assert_refused(zip_with([("index.jsonl", INDEX)]), backup.NOT_OURS)
        path = zip_with([])
        with open(path, "wb") as f:
            f.write(b"not a zip")
        self.assert_refused(path, backup.NOT_A_ZIP)

    def test_while_an_import_runs(self):
        home = a_record()
        path = backed_up(home)
        status = {"state": "running", "pid": os.getpid(), "verb": "", "progress": 0.4}
        with open(os.path.join(home, "status.json"), "w") as f:
            json.dump(status, f)
        with mock.patch("vitruvian.runs.running", return_value=True):
            self.assertEqual(backup.restore(ctx_of(home), path), (None, backup.BUSY))
            self.assertEqual(backup.back_up(ctx_of(home)), (None, backup.BUSY_BACKUP))

    def test_add_sends_a_backup_nowhere(self):
        home = a_record()
        got, code = helpers.run(home, "add", backed_up(home))
        self.assertNotEqual(code, 0)
        self.assertEqual(got["error"], "This is a Vitruvian backup. Restore it in Records, under Your data.")


class StoppedTest(unittest.TestCase):
    """A restore killed part way: the old record before its commit, the backup's whole after it."""

    def setUp(self):
        self.home = a_record()
        self.path = backed_up(self.home)
        helpers.write_index(self.home, [helpers.entry("weight", 81.0, "2026-10-29")])
        self.old = files_of(self.home)

    def test_stopped_while_staging(self):
        real = backup._stage

        def stage_then_stop(zf, manifest, staging):
            real(zf, manifest, staging)
            raise KeyboardInterrupt

        with mock.patch.object(backup, "_stage", stage_then_stop), self.assertRaises(KeyboardInterrupt):
            backup.restore(ctx_of(self.home), self.path)
        self.assertTrue(os.path.isdir(os.path.join(self.home, backup.RESTORING)))
        self.assertEqual(files_of(self.home), self.old)
        helpers.run(self.home, "card")
        self.assertFalse(os.path.exists(os.path.join(self.home, backup.RESTORING)))
        self.assertEqual(files_of(self.home), self.old)

    def test_stopped_while_placing(self):
        real, calls = os.replace, []

        def replace_then_stop(src, dst):
            calls.append(dst)
            if len(calls) == 4:
                raise KeyboardInterrupt
            real(src, dst)

        with mock.patch("os.replace", replace_then_stop), self.assertRaises(KeyboardInterrupt):
            backup.restore(ctx_of(self.home), self.path)
        helpers.run(self.home, "card")
        self.assertFalse(os.path.exists(os.path.join(self.home, backup.RESTORING)))
        with zipfile.ZipFile(self.path) as zf:
            for name in zf.namelist():
                if name != backup.MANIFEST:
                    self.assertEqual(files_of(self.home)[name], zf.read(name), name)


if __name__ == "__main__":
    unittest.main()
