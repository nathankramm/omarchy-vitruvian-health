"""Round 56, item 20: a test, a bench or a check by hand never reads the person's own Downloads or Documents. Rounds 54
and 55 listed names from the real ~/Downloads, once through the engine: recent-docs (Add's list, gone since round 79)
run with only VITRUVIAN_HOME set, HOME the account's own. With VITRUVIAN_HOME set, the engine now takes no folder of the
account's own Downloads or Documents, whether HOME's user-dirs.dirs or VITRUVIAN_DOWNLOADS names it, and reads the
record's own downloads/ instead.
A real install never sets VITRUVIAN_HOME: the window passes --data.

Nothing here lists or opens the real folders. The engine's checks compare paths, with a user-dirs.dirs of the test's
own, never the account's; and the run through the engine is made in this process, under the suite's guard
(tests/helpers.py, test_guard.py), which refuses the read itself."""

import contextlib
import io
import json
import os
import tempfile
import unittest
import uuid
from unittest import mock

import helpers
from vitruvian import cli, xdg

ACCOUNT_HOME = helpers.ACCOUNT_HOME
THEIRS = os.path.join(ACCOUNT_HOME, "Downloads")


def scratch():
    return tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])


class EngineTest(unittest.TestCase):
    def env(self, **more):
        """A scratch record, and a user-dirs.dirs of the test's own: the account's is never read."""
        env = {"VITRUVIAN_HOME": helpers.new_home(), "HOME": ACCOUNT_HOME, "XDG_CONFIG_HOME": scratch()}
        env.update(more)
        return env

    def own(self, env, name="downloads"):
        return os.path.join(env["VITRUVIAN_HOME"], name)

    def test_the_account_s_own_home_gives_the_record_s_own_downloads(self):
        for env in (self.env(), {k: v for k, v in self.env().items() if k != "HOME"}):
            with self.subTest(home=env.get("HOME")):
                self.assertEqual(xdg.downloads(env), self.own(env))
                self.assertEqual(xdg.user_dir(env, "DOCUMENTS"), self.own(env, "documents"))

    def test_vitruvian_downloads_naming_the_person_s_is_not_taken(self):
        for given in (THEIRS, os.path.join(THEIRS, "vitruvian-audit"), THEIRS + os.sep):
            with self.subTest(given=given):
                env = self.env(HOME=scratch(), VITRUVIAN_DOWNLOADS=given)
                self.assertEqual(xdg.downloads(env), self.own(env))

    def test_a_link_to_the_person_s_is_not_taken(self):
        link = os.path.join(scratch(), "dl")
        os.symlink(THEIRS, link)
        env = self.env(HOME=scratch(), VITRUVIAN_DOWNLOADS=link)
        self.assertEqual(xdg.downloads(env), self.own(env))

    def test_user_dirs_naming_the_person_s_under_a_scratch_home_is_not_taken(self):
        env = self.env(HOME=scratch())
        with open(os.path.join(env["XDG_CONFIG_HOME"], "user-dirs.dirs"), "w", encoding="utf-8") as f:
            f.write(f'XDG_DOWNLOAD_DIR="{THEIRS}"\n')
        self.assertEqual(xdg.downloads(env), self.own(env))

    def test_the_account_s_own_user_dirs_is_never_read_for_its_folder(self):
        """The account's HOME: its user-dirs.dirs may name the person's Downloads anywhere, in another language too.
        One of the test's own stands for it here, naming ~/Téléchargements."""
        env = self.env()
        with open(os.path.join(env["XDG_CONFIG_HOME"], "user-dirs.dirs"), "w", encoding="utf-8") as f:
            f.write('XDG_DOWNLOAD_DIR="$HOME/Téléchargements"\n')
        self.assertEqual(xdg.downloads(env), self.own(env))

    def test_a_folder_beside_the_person_s_is_not_in_it(self):
        beside = THEIRS + "-scratch-" + uuid.uuid4().hex
        self.assertEqual(xdg.downloads(self.env(HOME=scratch(), VITRUVIAN_DOWNLOADS=beside)), beside)

    def test_a_scratch_home_s_downloads_and_a_scratch_folder_given_are_read(self):
        """The positive control: what a test sets is what it gets."""
        home = scratch()
        self.assertEqual(xdg.downloads(self.env(HOME=home)), os.path.join(home, "Downloads"))
        given = scratch()
        self.assertEqual(xdg.downloads(self.env(VITRUVIAN_DOWNLOADS=given)), given)

    def test_the_engine_and_the_suite_name_the_same_home(self):
        self.assertEqual(xdg.account_home(), ACCOUNT_HOME)

    def test_an_install_s_run_takes_the_person_s_own(self):
        """No VITRUVIAN_HOME, as the window runs it: the person's Downloads, as ever (its path only)."""
        env = {"HOME": ACCOUNT_HOME, "XDG_CONFIG_HOME": scratch()}
        self.assertEqual(xdg.downloads(env), THEIRS)

    def test_backups_with_only_vitruvian_home_set_looks_in_the_record_s_own(self):
        """Round 54's run, in this process, under the suite's guard, with the one verb that may still look in Downloads:
        Restore from a backup's list. Add a document lists no folder since round 79 (item 111)."""
        home = helpers.new_home()
        env = {k: v for k, v in os.environ.items() if not k.startswith(("VITRUVIAN_", "XDG_"))}
        env.update(
            {
                "VITRUVIAN_HOME": home,
                "HOME": ACCOUNT_HOME,
                "XDG_CONFIG_HOME": scratch(),
                "VITRUVIAN_TODAY": "2026-10-30",
                "TZ": "America/Chicago",
            }
        )
        out = io.StringIO()
        mask = os.umask(0o077)
        self.addCleanup(os.umask, mask)
        with mock.patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(out):
            code = cli.main(["backups"])
        said = json.loads(out.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(said["backups"], [])
        self.assertNotIn("Downloads", said["text"])


if __name__ == "__main__":
    unittest.main()
