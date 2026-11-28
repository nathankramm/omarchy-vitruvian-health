"""Delete everything deletes only Vitruvian's own files (round 25, review #15, #16): inside docs, plans, proposals and
exports only the names Vitruvian writes, then the folder if empty; it says what stays (saved PDFs and pages, anything
else in the folder) and offers to open it; and it refuses while an import runs. Before, a custom data folder lost the
user's own docs/thesis.txt and plans/trip.md, and the window said "Everything Vitruvian kept was deleted." while the
exports stayed."""

import json
import os
import subprocess
import tempfile
import time
import unittest

import helpers
import scenarios

SHA = "a" * 64


def put(home, rel, text="x"):
    path = os.path.join(home, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def busy_home():
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only())
    put(home, f"docs/{SHA}.txt")
    put(home, "plans/2026-10-30.json", "{}")
    put(home, "proposals/01JABCDEFGHJKMNPQRSTVWXYZ0.json", "{}")
    return home


def delete(home, exports=None):
    env = {"VITRUVIAN_EXPORT_DIR": exports} if exports else None
    return helpers.run(home, "delete-all", "--confirm", "delete", env=env)


class OnlyItsOwnTest(unittest.TestCase):
    def test_your_own_files_in_its_folders_stay(self):
        home = busy_home()
        thesis, trip = put(home, "docs/thesis.txt"), put(home, "plans/trip.md")
        out, code = delete(home)
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.exists(thesis) and os.path.exists(trip))
        for rel in (f"docs/{SHA}.txt", "plans/2026-10-30.json", "proposals/01JABCDEFGHJKMNPQRSTVWXYZ0.json"):
            self.assertFalse(os.path.exists(os.path.join(home, rel)), rel)
        self.assertFalse(os.path.exists(os.path.join(home, "proposals")))
        self.assertFalse(out["folder_removed"])

    def test_what_stays_is_said(self):
        home = busy_home()
        put(home, "docs/thesis.txt")
        out, _ = delete(home)
        self.assertIn("1 other file stays in the data folder", out["text"])
        self.assertEqual(out["open"], home)

    def test_saved_pdfs_stay_and_are_named(self):
        exports = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "Vitruvian")
        put(exports, "Vitruvian 2026-11-11.pdf")
        put(exports, "Vitruvian 2026-11-11.html")
        home = busy_home()
        out, _ = delete(home, exports)
        self.assertTrue(os.path.exists(os.path.join(exports, "Vitruvian 2026-11-11.pdf")))
        self.assertIn("Your saved PDFs and pages stay", out["text"])
        self.assertEqual(out["open"], exports)

    def test_nothing_left_says_so(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, _ = delete(home)
        self.assertTrue(out["folder_removed"])
        self.assertEqual(out["open"], "")
        self.assertTrue(out["text"].startswith("Everything Vitruvian kept is deleted."), out["text"])


class TheAgentsHistoryTest(unittest.TestCase):
    """Review #18: the agent's transcripts hold every document and brief it read, outside the folder."""

    def test_the_message_names_it(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.height_only())
        out, _ = delete(home)
        self.assertIn("Claude Code in ~/.claude/projects", out["text"])
        self.assertIn("Vitruvian can't delete it.", out["text"])

    def test_the_readme_says_so(self):
        with open(os.path.join(helpers.REPO, "README.md"), encoding="utf-8") as f:
            text = " ".join(f.read().split())
        self.assertIn("Your agent keeps its own history", text)
        self.assertIn("~/.claude/projects", text)


class NotWhileImportingTest(unittest.TestCase):
    def test_a_running_import_refuses(self):
        home = busy_home()
        # two commands, so bash stays the process and keeps the import's name on its command line
        proc = subprocess.Popen(["bash", "-c", "sleep 30; true", "import-apple-health"])
        try:
            for _ in range(100):
                with open(f"/proc/{proc.pid}/cmdline", "rb") as f:
                    if b"import-apple-health" in f.read():
                        break
                time.sleep(0.02)
            with open(os.path.join(home, "status.json"), "w", encoding="utf-8") as f:
                json.dump({"state": "running", "pid": proc.pid, "verb": "import-apple-health"}, f)
            out, code = delete(home)
        finally:
            proc.kill()
            proc.wait()
        self.assertNotEqual(code, 0)
        self.assertIn("An import is running", out.get("error", ""))
        self.assertTrue(os.path.exists(os.path.join(home, "index.jsonl")))


if __name__ == "__main__":
    unittest.main()
