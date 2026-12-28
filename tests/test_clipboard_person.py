"""The clipboard is the person's (round 78, the marketplace review of #18936 at 3cd398b): an agent's run could run
plan-liftosaur-copy and put the training plan's link on the clipboard, with no preview and no click. Copy link, Copy
program text and Copy for your agent each write the clipboard, so each is the person's alone, in the window: an
agent's run is refused in the words every such write uses, and nothing reaches the clipboard. Nothing leaves this
computer: the clipboard is wl-copy's stand-in. Every value is synthetic."""

import json
import os
import subprocess
import tempfile
import unittest

import helpers
from test_liftosaur import DAY, FAKE_COPY, sample_home

PERSON_ONLY = "Only you can do this, in Vitruvian's window. Your agent can't."
BIN = os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian")
MARK = "Vitruvian request 01KAGENTRUN0000000000000000. Read the brief."


def clipboard():
    clip = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "clipboard")
    fake_home = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    return clip, {"VITRUVIAN_WL_COPY": FAKE_COPY, "VITRUVIAN_CLIP_FILE": clip, "HOME": fake_home}


def under(home, env, *args):
    """A verb run from an agent's shell: bash stays its parent and carries the request's mark, as an agent carries its
    prompt (runs.under)."""
    script = '"$0" "${@:2}"; rc=$?; : done; exit $rc'
    proc = subprocess.run(
        ["bash", "-c", script, BIN, MARK, *args],
        capture_output=True,
        text=True,
        env=helpers.engine_env(home, DAY, env),
    )
    try:
        return json.loads(proc.stdout), proc.returncode
    except ValueError:
        return {"ok": False, "error": proc.stdout + proc.stderr}, proc.returncode


class AgentRunTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = sample_home()
        out, code = helpers.run(cls.home, "plan-liftosaur", today=DAY)
        assert code == 0, out
        cls.sha = out["sha"]
        # round 80: Copy plan's fingerprint, "" before Copy for HeavySet
        cls.heavyset_sha = helpers.run(cls.home, "plan-heavyset", today=DAY, check=False)[0].get("sha", "")

    def refused(self, *args):
        clip, env = clipboard()
        out, code = under(self.home, env, *args)
        self.assertEqual((code, out.get("error")), (1, PERSON_ONLY), out)
        self.assertFalse(os.path.exists(clip), "something reached the clipboard")

    def test_copy_link_is_refused(self):
        self.refused("plan-liftosaur-copy", self.sha)

    def test_copy_program_text_is_refused(self):
        self.refused("plan-liftosaur-copy", self.sha, "--text")

    def test_copy_plan_for_heavyset_is_refused(self):
        """Round 80: Copy plan, HeavySet's routines on the clipboard, is the person's too."""
        self.refused("plan-heavyset-copy", self.heavyset_sha)

    def test_counting_a_plan_as_sent_is_refused(self):
        """Round 80h: a plan is sent once the window showed its code, never by an agent's run."""
        self.refused("plan-heavyset-sent", self.heavyset_sha)

    def test_copy_for_your_agent_is_refused(self):
        self.refused("export-copy")

    def test_reading_the_program_still_works(self):
        """plan-liftosaur only builds what the panel shows, and writes nothing anywhere."""
        out, code = under(self.home, clipboard()[1], "plan-liftosaur")
        self.assertEqual((code, out.get("sha")), (0, self.sha), out)
        out, code = under(self.home, clipboard()[1], "plan-heavyset", "--qr")
        self.assertEqual((code, out.get("sha")), (0, self.heavyset_sha), out)

    def test_the_window_still_copies(self):
        copies = (("plan-liftosaur-copy", self.sha), ("plan-liftosaur-copy", self.sha, "--text"), ("export-copy",))
        for args in copies + (("plan-heavyset-copy", self.heavyset_sha),):
            with self.subTest(verb=" ".join(args[:1] + args[2:])):
                clip, env = clipboard()
                out, code = helpers.run(self.home, *args, today=DAY, env=env)
                self.assertEqual((code, out.get("copied")), (0, True), out)
                self.assertTrue(os.path.exists(clip))


if __name__ == "__main__":
    unittest.main()
