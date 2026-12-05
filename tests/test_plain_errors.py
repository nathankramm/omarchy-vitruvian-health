"""Plain errors (round 26, item 5, D242; review #20, F13): an engine failure names its kind and where its log is,
never only "restart the shell", and a failed import keeps its cause and shows it."""

import contextlib
import io
import json
import os
import sqlite3
import unittest
import unittest.mock
import xml.etree.ElementTree as ET
import zipfile

import helpers
import scenarios
import test_apple_health as ah
from vitruvian import cli, failure, store


class EngineFailureTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.mockup())

    @unittest.skipIf(helpers.AS_ROOT, helpers.PAST_MODES)
    def test_a_record_it_cant_read(self):
        index = os.path.join(self.home, "index.jsonl")
        os.chmod(index, 0)
        try:
            out, code = helpers.run(self.home, "card", check=False)
        finally:
            os.chmod(index, 0o600)
        self.assertEqual(code, failure.EXIT_FAILED, out)
        self.assertEqual(out["failure"]["kind"], "record")
        self.assertIn("can't use its data folder", out["error"])
        self.assertIn("permission denied", out["error"])
        log = out["failure"]["log"]
        self.assertEqual(log, os.path.join(self.home, "engine.log"))
        # as the engine names a path: under the home folder with "~" (a TMPDIR there, as round 36's runs keep it); the
        # suite reads words, so the joiner a hyphen carries reads as nothing (round 46b)
        shown = store.shown_path(os.environ, log).replace("\u2060", "")
        self.assertIn(f"The details are in {shown}.", out["error"])
        self.assertNotIn("restart", out["error"].lower())
        with open(log, encoding="utf-8") as f:
            self.assertIn("PermissionError", f.read())
        self.assertEqual(os.stat(log).st_mode & 0o777, 0o600)

    @unittest.skipIf(helpers.AS_ROOT, helpers.PAST_MODES)
    def test_a_test_says_what_a_failed_verb_said_and_logged(self):
        """A test's engine run that fails says the engine's answer and its engine.log, where the traceback is: GitHub
        showed only "exit 3: ", the log in a folder the runner then removed (round 57, item 22)."""
        index = os.path.join(self.home, "index.jsonl")
        os.chmod(index, 0)
        try:
            with self.assertRaises(AssertionError) as caught:
                helpers.run(self.home, "card")
        finally:
            os.chmod(index, 0o600)
        said = str(caught.exception)
        self.assertIn("can't use its data folder", said)
        self.assertIn("PermissionError", said)

    @unittest.skipIf(helpers.AS_ROOT, helpers.PAST_MODES)
    def test_a_file_elsewhere_is_named_not_the_data_folder(self):
        """Round 28, review #28: an unreadable file in Downloads blamed the data folder."""
        locked = os.path.join(os.path.dirname(self.home), "locked.txt")
        with open(locked, "w", encoding="utf-8") as f:
            f.write("LDL 104 mg/dL")
        os.chmod(locked, 0)
        try:
            out, code = helpers.run(self.home, "add", locked, check=False)
        finally:
            os.chmod(locked, 0o600)
        self.assertEqual((code, out["failure"]["kind"]), (failure.EXIT_FAILED, "record"), out)
        said = store.shown_path(os.environ, locked).replace("\u2060", "")
        self.assertTrue(out["error"].startswith(f"Vitruvian can't use {said}: permission denied."), out["error"])
        self.assertNotIn("data folder", out["error"])

    def test_a_bug(self):
        """Any other failure says it was unexpected, that a restart won't fix it, and where the log is."""
        broken = dict(cli.VERBS)
        broken["card"] = lambda ctx, args: {}["no such key"]
        out = io.StringIO()
        env = {"VITRUVIAN_HOME": self.home, "VITRUVIAN_TODAY": "2026-10-30"}
        saved = cli.VERBS
        cli.VERBS = broken
        try:
            with contextlib.redirect_stdout(out), unittest.mock.patch.dict(os.environ, env):
                code = cli.main(["card"])
        finally:
            cli.VERBS = saved
        answer = json.loads(out.getvalue())
        self.assertEqual((code, answer["failure"]["kind"]), (failure.EXIT_FAILED, "bug"))
        self.assertTrue(answer["error"].startswith("Vitruvian's engine hit a problem it didn't expect."))
        self.assertIn("Restarting won't fix it.", answer["error"])

    def test_no_folder_points_at_the_shells_log(self):
        msg = failure.message({}, store.Store("/nonexistent"), KeyError("x"), "")
        self.assertIn("quickshell log -p /usr/share/omarchy/shell", msg)


class WindowTest(unittest.TestCase):
    def engine_qml(self):
        with open(os.path.join(helpers.REPO, "qml", "Engine.qml"), encoding="utf-8") as f:
            return f.read()

    def test_the_window_shows_the_engines_words_for_a_failure(self):
        text = self.engine_qml()
        rejection = text[text.index("function rejection") : text.index("function refusalFacts")]
        self.assertIn("parsed.failure", rejection)
        self.assertIn("return parsed.error;", rejection)
        # only an update is fixed by a restart
        self.assertEqual(rejection.count("restart shell"), 1)
        self.assertIn("quickshell log -p /usr/share/omarchy/shell", rejection)


class ImportCauseTest(unittest.TestCase):
    """A failed import's cause is kept in its run's line and shown in its message (F13)."""

    def setUp(self):
        self.home = helpers.new_home()
        helpers.write_index(self.home, scenarios.mockup())

    def broken_export(self):
        folder = os.path.dirname(ah.make_zip([]))
        bad = os.path.join(folder, "broken.zip")
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("apple_health_export/export.xml", '<?xml version="1.0"?>\n<HealthData>\n <Record type=')
        return bad

    def test_the_cause_is_said_and_kept(self):
        out, code = helpers.run(self.home, "import-apple-health", self.broken_export(), check=False)
        self.assertEqual(code, 1, out)
        self.assertIn("its XML is damaged", out["error"])
        card, _ = helpers.run(self.home, "card")
        self.assertIn("its XML is damaged", card["import"]["message"])
        (run,) = os.listdir(os.path.join(self.home, "imports"))
        with open(os.path.join(self.home, "imports", run), encoding="utf-8") as f:
            kept = json.load(f)
        self.assertEqual(kept["state"], "failed")
        # .get: a run that kept no cause fails here, never crashes (a crash alone kills no mutant)
        self.assertIn("line 3", kept.get("cause", ""))
        self.assertTrue(os.path.isfile(os.path.join(self.home, "engine.log")))

    def test_every_cause_reads_as_words(self):
        for error in (
            zipfile.BadZipFile("x"),
            EOFError(),
            ET.ParseError("x"),
            sqlite3.DatabaseError("x"),
            OSError(13, "Permission denied"),
        ):
            with self.subTest(error=error):
                words = failure.cause(error)
                self.assertNotIn("Error", words)
                self.assertTrue(words[0].islower(), words)


if __name__ == "__main__":
    unittest.main()
