"""Every print works whatever TMPDIR holds, 1 to 200 characters or unset (round 50, D451). Chromium binds its singleton
socket at <its TMPDIR>/org.chromium.Chromium.XXXXXX/SingletonSocket and refuses a socket path of 108 bytes or more
(sun_path's size): measured, Chromium 158 prints with a TMPDIR of 62 characters and aborts at 63 with "Socket path too
long"; Chrome's com.google.Chrome.XXXXXX leaves it 66. The print's scratch folder is the browser's TMPDIR, 39
characters past the folder it is made in, and the engine kept a TMPDIR of up to 40 characters for it, so from 24 to 40
every print failed. Every value is synthetic."""

import os
import random
import shutil
import string
import tempfile
import unittest
from unittest import mock

import helpers
from vitruvian import verbs_export

# where each browser binds its socket in the TMPDIR it is given, read from its own refusal (process_singleton_posix.cc)
SOCKETS = {
    "Chromium": os.path.join("org.chromium.Chromium.XXXXXX", "SingletonSocket"),
    "Google Chrome": os.path.join("com.google.Chrome.XXXXXX", "SingletonSocket"),
}
# Chromium's is the longer, so the engine leaves room for it whichever it finds
LONGEST = SOCKETS["Chromium"]
# sun_path holds 108 bytes, its NUL included; Chromium refuses a path that fills it
SOCKET_MAX = 107
LENGTHS = range(1, 201)
SHORT = "/tmp"


def room(folder):
    """The socket path Chromium would bind with `folder` as its TMPDIR, in bytes."""
    return len(os.fsencode(os.path.join(folder, LONGEST)))


class Folders:
    """A TMPDIR of exactly n characters: a folder made in /tmp from 6 on, and under 6 what an absolute path that short
    can be: the root, which no user writes, and /tmp itself. Each folder made goes at the end."""

    def __init__(self, test):
        self.holder = tempfile.mkdtemp(prefix="", dir=SHORT)
        test.addCleanup(shutil.rmtree, self.holder, True)
        self.test = test

    def of(self, n):
        if n <= 5:
            return ("/", "/.", "/..", SHORT, SHORT + "/")[n - 1]
        if n <= len(self.holder) + 1:
            return self._in_short(n - len(SHORT) - 1)
        path = os.path.join(self.holder, "d" * (n - len(self.holder) - 1))
        os.makedirs(path, exist_ok=True)
        return path

    def _in_short(self, size):
        for _ in range(1000):
            path = os.path.join(SHORT, "".join(random.choices(string.ascii_lowercase + string.digits, k=size)))
            try:
                os.mkdir(path, 0o700)
            except FileExistsError:
                continue
            self.test.addCleanup(shutil.rmtree, path, True)
            return path
        raise AssertionError(f"no free name of {size} characters in {SHORT}")


def scratch_under(tmpdir, store_path):
    """The engine's scratch folder for a print with TMPDIR as given (None: unset), and the folder Python reads it as."""
    env = {k: v for k, v in os.environ.items() if k not in ("TMPDIR", "TEMP", "TMP")}
    if tmpdir is not None:
        env["TMPDIR"] = tmpdir
    with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(tempfile, "tempdir", None):
        own = tempfile.gettempdir()
        made = verbs_export._scratch(store_path)
    os.rmdir(made)
    return made, own


@unittest.skipUnless(os.path.isdir(SHORT) and os.access(SHORT, os.W_OK), "needs a /tmp this user writes")
class EveryLengthTest(unittest.TestCase):
    def test_chromiums_socket_fits_at_every_length(self):
        folders = Folders(self)
        home = helpers.new_home()
        for n in (None, *LENGTHS):
            tmpdir = None if n is None else folders.of(n)
            with self.subTest(length=n):
                if tmpdir is not None:
                    self.assertEqual(len(tmpdir), n)
                made, own = scratch_under(tmpdir, home)
                self.assertLessEqual(room(made), SOCKET_MAX, made)

    def test_the_persons_tmpdir_is_kept_wherever_the_socket_fits_in_it(self):
        """Only a TMPDIR the socket can't fit in sends the print elsewhere: one of /tmp or /var/tmp."""
        folders = Folders(self)
        home = helpers.new_home()
        name = len(verbs_export.SCRATCH_PREFIX + verbs_export.folder_tag(home)) + 8
        for n in LENGTHS:
            tmpdir = folders.of(n)
            with self.subTest(length=n):
                made, own = scratch_under(tmpdir, home)
                fits = room(os.path.join(own, "x" * name)) <= SOCKET_MAX
                self.assertEqual(os.path.dirname(made) == own, fits, (made, own))
                self.assertIn(os.path.dirname(made), (own, *verbs_export.SHORT_BASES), made)

    def test_a_name_in_another_script_counts_by_its_bytes(self):
        """A socket path is bytes: 20 characters of Greek are 40 bytes, past the room the socket needs."""
        folders = Folders(self)
        greek = os.path.join(folders.holder, "α" * (20 - len(folders.holder) - 1))
        os.makedirs(greek)
        made, own = scratch_under(greek, helpers.new_home())
        self.assertEqual(own, greek)
        self.assertLessEqual(room(made), SOCKET_MAX, made)
        self.assertNotEqual(os.path.dirname(made), greek)


if __name__ == "__main__":
    unittest.main()
