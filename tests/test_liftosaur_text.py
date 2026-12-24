"""Copy for Liftosaur, round 78 (item 94): Liftosaur gets the training days only, and the panel says once that
progression and habits stay in Vitruvian; Copy program text puts the same program on the clipboard as text, for
Liftosaur's web editor, through the same clipboard call and the same check that the plan still builds what was shown.
Nothing leaves this computer: the copy goes to wl-copy's stand-in, and the link's format is unchanged. Every value is
synthetic."""

import datetime as dt
import os
import tempfile
import unittest

import helpers
import test_seamless
from test_liftosaur import DAY, FAKE_COPY, decode, sample_home
from vitruvian import verbs_liftosaur

KEPT = "Your progression and habits stay in Vitruvian; Liftosaur gets the training days."
WEB = (
    "Or, with a free Liftosaur account: open liftosaur.com/planner on a computer, choose Full Program, paste the "
    "program text over what is there, and choose Add this program to your account. It appears in Liftosaur on your "
    "phone."
)


def clipboard():
    """A scratch file wl-copy's stand-in writes, and the env that points it there."""
    clip = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "clipboard")
    return clip, {"VITRUVIAN_WL_COPY": FAKE_COPY, "VITRUVIAN_CLIP_FILE": clip}


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class TrainingDaysOnlyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = sample_home()
        cls.out, cls.code = helpers.run(cls.home, "plan-liftosaur", today=DAY)

    def test_the_program_has_no_progression_and_no_habits(self):
        self.assertEqual(self.code, 0, self.out)
        week = decode(self.out["link"])["program"]["weeks"][0]
        self.assertEqual(set(week), {"name", "days"})
        self.assertNotIn("Habit:", self.out["text"])
        self.assertNotIn("Lifts:", self.out["text"])
        self.assertTrue(self.out["text"].startswith("# Week 1\n"), self.out["text"][:80])

    def test_the_panel_says_so_once(self):
        self.assertEqual(self.out.get("kept"), KEPT)

    def test_its_words_for_the_text(self):
        self.assertEqual((self.out.get("copy_text"), self.out.get("web")), ("Copy program text", WEB))
        # the sample's one exercise Liftosaur has no name for: the text can't bring it, the link does
        self.assertEqual(
            self.out.get("customs_text"),
            "The program text can't bring Floor Press: add it in Liftosaur as an exercise of your own first.",
        )


class CopyTextTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = sample_home()
        cls.out = helpers.run(cls.home, "plan-liftosaur", today=DAY)[0]

    def test_it_copies_the_text_shown(self):
        clip, env = clipboard()
        out, code = helpers.run(self.home, "plan-liftosaur-copy", self.out["sha"], "--text", today=DAY, env=env)
        self.assertEqual((code, out.get("copied"), out.get("said")), (0, True, "Copied the program text."), out)
        self.assertEqual(read(clip), self.out["text"])
        self.assertEqual(read(clip + ".args").split(), ["--sensitive"])

    def test_the_link_says_which_it_copied(self):
        clip, env = clipboard()
        out, code = helpers.run(self.home, "plan-liftosaur-copy", self.out["sha"], today=DAY, env=env)
        self.assertEqual((code, out.get("said")), (0, "Copied the link."), out)
        self.assertEqual(read(clip), self.out["link"])

    def test_a_program_no_longer_shown_is_never_copied(self):
        clip, env = clipboard()
        out, code = helpers.run(self.home, "plan-liftosaur-copy", "0123456789abcdef", "--text", today=DAY, env=env)
        self.assertEqual((code, out.get("error")), (1, verbs_liftosaur.CHANGED), out)
        self.assertFalse(os.path.exists(clip))

    def test_only_text_is_a_second_word(self):
        clip, env = clipboard()
        out, code = helpers.run(self.home, "plan-liftosaur-copy", self.out["sha"], "--qr", today=DAY, env=env)
        self.assertEqual(code, 1, out)
        self.assertFalse(os.path.exists(clip))


# the panel opened, Liftosaur picked under Export to workout app (round 80), its words, then Copy program text with a
# real click
PANEL = """
    { until: function () { var b = rig.byName("plan-export"); return b !== null && rig.shownChain(b); },
      timeout: 60000 },
    function () { rig.clickItem(rig.byName("plan-export")); },
    { until: function () { var r = rig.byName("workout-app-liftosaur"); return r !== null && rig.shownChain(r); },
      timeout: 30000 },
    function () { rig.clickItem(rig.byName("workout-app-liftosaur")); },
    { until: function () { var p = rig.byName("liftosaur-panel"); return p !== null && rig.shownChain(p); },
      timeout: 30000 },
    600,
    function () {
        ["kept", "web"].forEach(function (k) {
            var t = rig.byName("liftosaur-" + k);
            rig.say(k, t === null ? "" : t.text);
        });
        var copy = rig.byName("liftosaur-copy-text");
        if (copy !== null)
            rig.clickItem(copy);
    },
    { wait: "Copied the program text.", timeout: 30000 },
    function () { rig.say("said", rig.byText("Copied the program text.") !== null); },
"""


@unittest.skipUnless(test_seamless.HAS_SHELL, test_seamless.NEEDS)
class WindowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = test_seamless.sample("--near")
        cls.clip, env = clipboard()
        cls.m = test_seamless.journey(cls.data, "plan", PANEL, width=1100, env=env)
        # the sample is dated today, as the journey runs
        cls.text = helpers.run(cls.data, "plan-liftosaur", today=dt.date.today().isoformat())[0].get("text")

    def test_the_panel_says_what_stays_and_the_web_editors_way(self):
        self.assertNotIn("miss", self.m)
        self.assertEqual((self.m.get("kept"), self.m.get("web")), (KEPT, WEB))

    def test_copy_program_text_copies_the_text_shown(self):
        self.assertEqual(self.m.get("said"), "true")
        self.assertTrue(os.path.exists(self.clip), self.m)
        self.assertEqual(read(self.clip), self.text)


# a narrow, short window: the click brings the button into view, and what it did must show without a scroll, clear of
# the bottom's fade and footer as the tab's end is (round 78's pictures: "Copied the program text." under the buttons
# fell past the window's edge at 760 px, then sat dimmed under the fade)
NARROW = (
    PANEL
    + """
    600,
    function () {
        var r = rig.byName("liftosaur-result"), s = rig.scroller();
        if (r === null || s === null) { rig.say("miss", "result"); return; }
        var top = r.mapToItem(s, 0, 0).y;
        rig.say("result_in_view", top >= 0 && top + r.height + s.endPadding <= s.height);
    },
"""
)


@unittest.skipUnless(test_seamless.HAS_SHELL, test_seamless.NEEDS)
class NarrowWindowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = test_seamless.sample("--near")
        cls.clip, env = clipboard()
        cls.m = test_seamless.journey(cls.data, "plan", NARROW, width=760, env=env, height=600)

    def test_what_the_copy_did_shows_in_view(self):
        self.assertNotIn("miss", self.m)
        self.assertEqual(self.m.get("said"), "true")
        self.assertEqual(self.m.get("result_in_view"), "true", self.m)


if __name__ == "__main__":
    unittest.main()
