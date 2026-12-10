"""tools/golden.py's scratch folder and what runs in it (round 61, R61-1, R61-2, D483; the marketplace review of
#17608): a capture clears and removes only a folder it made, and ends only what its run started. A folder with no
proof that a capture made it, empty or not, a link and what it points to, a file, another user's folder, and a proof
copied into another folder or carried by a moved one, are all left byte for byte, and the capture stops and names the
path. An earlier capture's folder is cleared and reused; one a capture still runs in is refused. A capture's end
removes its folder only while it holds that capture's own proof, and a test module's folder only while it is the
folder made for it. Its end asks each process that carries its run's mark to end before it ends it outright, with
what that process started; a process that only names its folder is left."""

import contextlib
import importlib.util
import io
import json
import os
import secrets
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

import helpers

TOOL = os.path.join(helpers.REPO, "tools", "golden.py")
# a commit no repository holds: a capture that took its folder stops at the copy, before any test module runs
NO_COMMIT = "0" * 40


def load():
    spec = importlib.util.spec_from_file_location("golden", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


golden = load()


def scratch():
    return tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])


def snapshot(top):
    """Every folder, file and link under `top` and `top` itself: its kind, inode, mode, and bytes or target."""
    found = {}
    for folder, names, files in os.walk(top):
        for name in [None, *names, *files]:
            path = folder if name is None else os.path.join(folder, name)
            info = os.lstat(path)
            shown = (os.path.relpath(path, top), info.st_ino, stat.S_IMODE(info.st_mode))
            if stat.S_ISLNK(info.st_mode):
                found[shown] = os.readlink(path)
            elif stat.S_ISDIR(info.st_mode):
                found[shown] = "folder"
            else:
                with open(path, "rb") as f:
                    found[shown] = f.read()
    return found


def folder_of_files(root, name="mine"):
    """A folder a person might name by mistake: files, a subfolder, a private file."""
    top = os.path.join(root, name)
    os.makedirs(os.path.join(top, "notes", "2026"))
    with open(os.path.join(top, "draft.txt"), "w", encoding="utf-8") as f:
        f.write("unsaved work\n")
    with open(os.path.join(top, "notes", "2026", "plan.md"), "w", encoding="utf-8") as f:
        f.write("# plan\n")
    os.chmod(os.path.join(top, "notes", "2026", "plan.md"), 0o600)
    return top


def earlier_capture(path, run="0" * 32):
    """A folder as an earlier capture left it: made 0700 with its proof first, then what the capture made in it."""
    os.mkdir(path, 0o700)
    info = os.lstat(path)
    proof = {"made_by": "tools/golden.py capture", "path": path, "dev": info.st_dev, "ino": info.st_ino, "run": run}
    with open(os.path.join(path, ".golden-capture"), "w", encoding="utf-8") as f:
        f.write(json.dumps(proof, sort_keys=True) + "\n")
    os.makedirs(os.path.join(path, "tree", "tests"))
    with open(os.path.join(path, "tree", "tests", "left.txt"), "w", encoding="utf-8") as f:
        f.write("an earlier capture's copy\n")
    return path


def capture(folder):
    """A capture with `folder` as its scratch, of a commit that isn't there: it stops at the copy if it took it."""
    out = os.path.join(scratch(), "out")
    argv = ["/usr/bin/python3", "-B", TOOL, "capture", out, "--scratch", folder, "--at", NO_COMMIT]
    return subprocess.run(argv, capture_output=True, text=True, timeout=300)


class RefusedTest(unittest.TestCase):
    """What the capture didn't make stays as it was, and the capture says why it stopped."""

    def assert_refused(self, folder, done, why):
        self.assertNotEqual(done.returncode, 0, done.stdout)
        self.assertIn(f"golden: {folder} {why}", done.stderr)
        self.assertIn("changes nothing", done.stderr)

    def test_a_folder_of_other_files_survives_byte_for_byte(self):
        folder = folder_of_files(scratch())
        before = snapshot(folder)
        done = capture(folder)
        self.assertEqual(snapshot(folder), before)
        self.assert_refused(folder, done, "holds no proof that a golden capture made it")

    def test_an_empty_folder_with_no_proof_is_refused_not_deleted(self):
        folder = os.path.join(scratch(), "empty")
        os.mkdir(folder, 0o755)
        before = snapshot(folder)
        done = capture(folder)
        self.assertEqual(snapshot(folder), before)
        self.assert_refused(folder, done, "holds no proof that a golden capture made it")

    def test_a_link_and_the_folder_it_points_to_survive(self):
        root = scratch()
        target = folder_of_files(root)
        link = os.path.join(root, "link")
        os.symlink(target, link)
        before = snapshot(target)
        done = capture(link)
        self.assertTrue(os.path.islink(link))
        self.assertEqual(os.readlink(link), target)
        self.assertEqual(snapshot(target), before)
        self.assert_refused(link, done, "is a link, and a capture never clears through one")

    def test_a_link_to_an_earlier_capture_s_folder_is_refused_too(self):
        root = scratch()
        target = earlier_capture(os.path.join(root, "made"))
        link = os.path.join(root, "link")
        os.symlink(target, link)
        before = snapshot(target)
        done = capture(link)
        self.assertEqual(snapshot(target), before)
        self.assert_refused(link, done, "is a link, and a capture never clears through one")

    def test_a_file_survives(self):
        path = os.path.join(scratch(), "notes.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write("not a folder\n")
        done = capture(path)
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read(), "not a folder\n")
        self.assert_refused(path, done, "is not a folder")

    def test_a_proof_copied_into_another_folder_or_a_moved_folder_proves_nothing(self):
        """A copy elsewhere, the folder moved, and a copy put back where the capture made it, as a restore would."""
        root = scratch()
        made = earlier_capture(os.path.join(root, "made"))
        copied = os.path.join(root, "copied")
        shutil.copytree(made, copied)
        moved = os.path.join(root, "moved")
        os.rename(made, moved)
        restored = earlier_capture(os.path.join(root, "restored"))
        shutil.copytree(restored, restored + "-copy")
        shutil.rmtree(restored)
        os.rename(restored + "-copy", restored)
        for folder in (copied, moved, restored):
            with self.subTest(folder=os.path.basename(folder)):
                before = snapshot(folder)
                done = capture(folder)
                self.assertEqual(snapshot(folder), before)
                self.assert_refused(folder, done, "holds no proof that a golden capture made it")

    def test_another_user_s_folder_survives(self):
        """No test can make a folder of another user's without root: this one's own folder, read as another's."""
        folder = earlier_capture(os.path.join(scratch(), "made"))
        before = snapshot(folder)
        out = os.path.join(scratch(), "out")
        said = ""
        with mock.patch("os.getuid", return_value=os.getuid() + 1):
            try:
                golden.main(["capture", out, "--scratch", folder, "--at", NO_COMMIT])
            except SystemExit as e:
                said = str(e.code)
            except Exception as e:  # the copy of a commit that isn't there: the folder was taken
                said = repr(e)
        self.assertEqual(snapshot(folder), before)
        self.assertIn(f"golden: {folder} is another user's", said)


class TakenTest(unittest.TestCase):
    """What a capture made is cleared, reused and removed."""

    def test_an_earlier_capture_s_folder_is_cleared_and_used(self):
        folder = earlier_capture(os.path.join(scratch(), "made"))
        done = capture(folder)
        self.assertNotEqual(done.returncode, 0, done.stdout)
        self.assertNotIn("changes nothing", done.stderr)
        # it took the folder, stopped at the copy, and its end removed what it made, whatever stopped it
        self.assertFalse(os.path.lexists(folder), done.stderr)

    def test_a_new_folder_is_made_0700_and_removed_at_the_end(self):
        folder = os.path.join(scratch(), "new", "scratch")
        done = capture(folder)
        self.assertNotIn("changes nothing", done.stderr)
        self.assertFalse(os.path.lexists(folder), done.stderr)

    def test_the_folder_is_reused_cleared_0700_with_a_new_proof(self):
        folder = earlier_capture(os.path.join(scratch(), "made"))
        os.chmod(folder, 0o755)
        inode = os.lstat(folder).st_ino
        held = golden.Scratch(folder)
        held.take()
        try:
            self.assertEqual(os.lstat(folder).st_ino, inode)
            self.assertEqual(stat.S_IMODE(os.lstat(folder).st_mode), 0o700)
            self.assertEqual(os.listdir(folder), [".golden-capture"])
            with open(os.path.join(folder, ".golden-capture"), encoding="utf-8") as f:
                proof = json.load(f)
            self.assertEqual(proof["run"], held.run)
            self.assertNotEqual(proof["run"], "0" * 32)
            self.assertEqual(stat.S_IMODE(os.lstat(os.path.join(folder, ".golden-capture")).st_mode), 0o600)
        finally:
            held.drop()
        self.assertFalse(os.path.lexists(folder))

    def test_a_folder_a_capture_still_runs_in_is_refused(self):
        folder = os.path.join(scratch(), "running")
        held = golden.Scratch(folder)
        held.take()
        try:
            self.assertEqual(stat.S_IMODE(os.lstat(folder).st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(os.lstat(os.path.join(folder, ".golden-capture")).st_mode), 0o600)
            with open(os.path.join(folder, "working.txt"), "w", encoding="utf-8") as f:
                f.write("a running capture's\n")
            before = snapshot(folder)
            done = capture(folder)
            self.assertEqual(snapshot(folder), before)
            self.assertIn(f"golden: {folder} is a capture's that is still running", done.stderr)
        finally:
            held.drop()

    def test_the_end_leaves_a_folder_that_isn_t_the_one_it_made(self):
        """Another folder put at the path, or the folder's proof now another run's: the end removes neither."""
        root = scratch()
        folder = os.path.join(root, "scratch")
        held = golden.Scratch(folder)
        held.take()
        os.rename(folder, os.path.join(root, "moved-away"))
        other = folder_of_files(root, "scratch")
        before = snapshot(other)
        with contextlib.redirect_stdout(io.StringIO()) as said:
            held.drop()
        self.assertEqual(snapshot(other), before)
        self.assertIn(f"golden: {folder} is no longer the folder this capture made", said.getvalue())

        folder = os.path.join(root, "again")
        held = golden.Scratch(folder)
        held.take()
        proof = os.path.join(folder, ".golden-capture")
        with open(proof, encoding="utf-8") as f:
            text = f.read().replace(held.run, "f" * 32)
        os.unlink(proof)
        with open(proof, "w", encoding="utf-8") as f:
            f.write(text)
        before = snapshot(folder)
        with contextlib.redirect_stdout(io.StringIO()) as said:
            held.drop()
        self.assertEqual(snapshot(folder), before)
        self.assertIn(f"golden: {folder} no longer holds this capture's proof", said.getvalue())


SWAP = '''import os
import unittest


class Swap(unittest.TestCase):
    def test_swap(self):
        """The folder of every module's own folder put aside, a link to another folder in its place."""
        modules = os.path.dirname(os.environ["TMPDIR"])
        os.rename(modules, modules + "-aside")
        os.symlink(os.environ["GOLDEN_TEST_ELSEWHERE"], modules)
'''


class ModuleFolderTest(unittest.TestCase):
    def test_a_module_s_folder_goes_only_while_it_is_the_one_made_for_it(self):
        """A module that puts a link where its folder's parent was: what the link leads to is not removed."""
        root = scratch()
        tree, capture_folder, out = (os.path.join(root, n) for n in ("tree", "scratch", "out"))
        os.makedirs(os.path.join(tree, "tests"))
        with open(os.path.join(tree, "tests", "test_swap.py"), "w", encoding="utf-8") as f:
            f.write(SWAP)
        os.makedirs(os.path.join(capture_folder, "m"))
        os.makedirs(os.path.join(out, "suite"))
        elsewhere = os.path.join(root, "elsewhere")
        folder_of_files(elsewhere, "test_swap")
        before = snapshot(elsewhere)
        with mock.patch.dict(os.environ, {"GOLDEN_TEST_ELSEWHERE": elsewhere}):
            name, verdict = golden.run_module("test_swap", out, capture_folder, tree, None, 120)
        self.assertEqual((name, verdict["ran"], verdict["failed"]), ("test_swap", 1, []), verdict)
        self.assertEqual(snapshot(elsewhere), before)


# a stand-in for what a capture starts: ready once its handlers are set; "asks" notes a SIGTERM and ends, "deaf"
# ignores it, "parent" starts a child with no environment at all, so not the run's mark either
STANDIN = """
import os, signal, subprocess, sys, time

ready, asked, how = sys.argv[1:4]


def on_term(*_):
    with open(asked, "w") as f:
        f.write("asked")
    sys.exit(0)


if how == "asks":
    signal.signal(signal.SIGTERM, on_term)
elif how == "deaf":
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
child = 0
if how == "parent":
    child = subprocess.Popen([sys.executable, "-I", "-c", "import time\\nwhile True: time.sleep(0.05)"], env={}).pid
with open(ready + ".tmp", "w") as f:
    f.write(str(child))
os.replace(ready + ".tmp", ready)
while True:
    time.sleep(0.05)
"""


def running(pid):
    """True while `pid` runs: one ended and not yet reaped doesn't."""
    try:
        with open(f"/proc/{pid}/stat", encoding="utf-8", errors="replace") as f:
            return f.read().rsplit(")", 1)[1].split()[0] not in ("Z", "X")
    except (OSError, IndexError):
        return False


class StopTest(unittest.TestCase):
    """A capture's end ends what its run started the way a print's cleanup does (D482). The run's name is the same
    string as the folder's here, so a process with only the folder's mark is one the run never started."""

    def start(self, how, **marks):
        folder = scratch()
        ready, asked = os.path.join(folder, "ready"), os.path.join(folder, "asked")
        env = {k: v for k, v in os.environ.items() if not k.startswith("GOLDEN_")}
        env.update(marks)
        argv = [sys.executable, "-I", "-c", STANDIN, ready, asked, how]
        proc = subprocess.Popen(argv, env=env, start_new_session=True)
        self.addCleanup(self.stop, proc)
        self.assertTrue(helpers.wait_for(lambda: os.path.exists(ready), timeout=60))
        with open(ready, encoding="utf-8") as f:
            return proc, asked, int(f.read())

    def stop(self, proc):
        """The stand-in and its child, ended by their group before the stand-in is reaped, while it is still theirs."""
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid, signal.SIGKILL)
        proc.wait()

    def test_a_process_with_the_folder_s_mark_and_not_the_run_s_is_left(self):
        run = secrets.token_hex(16)
        proc, _, _ = self.start("asks", GOLDEN_SCRATCH=run)
        self.assertEqual(golden.stop_started(run), 0)
        self.assertTrue(running(proc.pid))

    def test_the_run_s_process_is_asked_first(self):
        run = secrets.token_hex(16)
        proc, asked, _ = self.start("asks", GOLDEN_SCRATCH=run, GOLDEN_RUN=run)
        self.assertEqual(golden.stop_started(run), 1)
        self.assertTrue(os.path.exists(asked))
        self.assertFalse(running(proc.pid))

    def test_one_that_stays_when_asked_is_ended_outright_a_second_later(self):
        run = secrets.token_hex(16)
        proc, _, _ = self.start("deaf", GOLDEN_SCRATCH=run, GOLDEN_RUN=run)
        begun = time.monotonic()
        self.assertEqual(golden.stop_started(run), 1)
        self.assertGreaterEqual(time.monotonic() - begun, 0.9)
        self.assertFalse(running(proc.pid))

    def test_what_a_capture_starts_carries_its_run_s_name_and_only_while_it_runs(self):
        """Whatever the capture starts inherits GOLDEN_RUN, the name in its folder's proof; after it, nothing does."""
        folder, out = os.path.join(scratch(), "scratch"), os.path.join(scratch(), "out")
        seen = {}

        def copied(tree, commit):
            with open(os.path.join(folder, ".golden-capture"), encoding="utf-8") as f:
                seen["proof"] = json.load(f)["run"]
            seen["given"] = golden.base_env(out, folder, tree, "", "")["GOLDEN_RUN"]
            raise RuntimeError("stopped at the copy")

        with mock.patch.dict(os.environ), mock.patch.object(golden, "copy_tree", copied):
            os.environ.pop("GOLDEN_RUN", None)
            with self.assertRaises(RuntimeError):
                golden.main(["capture", out, "--scratch", folder])
            self.assertNotIn("GOLDEN_RUN", os.environ)
        self.assertEqual(seen["given"], seen["proof"])
        self.assertEqual(len(seen["proof"]), 32)
        self.assertFalse(os.path.lexists(folder))

    def test_what_the_run_s_process_started_ends_with_it(self):
        run = secrets.token_hex(16)
        proc, _, child = self.start("parent", GOLDEN_SCRATCH=run, GOLDEN_RUN=run)
        self.assertTrue(running(child))
        self.assertEqual(golden.stop_started(run), 1)
        self.assertTrue(helpers.wait_for(lambda: not running(child), timeout=10))
        self.assertFalse(running(proc.pid))


if __name__ == "__main__":
    unittest.main()
