"""Copy for HeavySet's verbs (round 80, item 121): plan-heavyset says the shown plan's routines, its panel's words and,
with --qr, the codes to scan, each read back to the exact text by the tests' own reader and, where it is installed, by
zbarimg; plan-heavyset-copy puts that text on the clipboard, only while the plan still builds it. They read and write
nothing else, and nothing leaves this computer: the clipboard is wl-copy's stand-in. Every value is synthetic."""

import datetime as dt
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import helpers
import qr_oracle
from test_coach import HOME_GYM, cardio, check, coach_home, exercise, save_profile, valid_plan
from test_heavyset import SAMPLE, SAMPLE_LEFT_OUT, broken
from test_liftosaur import DAY, FAKE_COPY, sample_home
from test_qr import png

try:
    from vitruvian import verbs_heavyset
except ImportError:  # before round 80: no Copy for HeavySet
    verbs_heavyset = None

# round 80b: the route the owner walked on an iPhone, the shortcut first, then HeavySet's own paste button; round 80d:
# from the top of Routines, and a later day's into the plan's folder, opened on the folder screen; round 80e: every tap
# by name, iOS's Allow Paste too, and where the plan is at the end
TAPS = [
    "2. At the top of Routines, tap the paste button (the middle one, between Edit and +).",
    # round 80e's pictures at 760 px: a line that started with ›, so each keeps to the word before it
    "3. Tap Allow Paste. To skip this next time: Settings\u00a0› Apps\u00a0› HeavySet\u00a0› "
    "Paste from Other Apps\u00a0› Allow.",
    "4. Tap Import, then Choose.",
]
NO_SHORTCUT = (
    "No shortcut? Point the Camera at the code, tap the code button at the bottom right, then Copy; open HeavySet and, "
    "at the top of Routines, tap paste."
)
SHORTCUT = "https://www.icloud.com/shortcuts/3de5ea5eb3b54f48a4934bb369b6e75c"
SETUP = {
    "link": "First time? Add the shortcut ›",
    "line": "Scan with your iPhone's Camera and tap Add Shortcut.",
    "url": SHORTCUT,
    "allow": "If iOS asks each time, set Settings › Apps › HeavySet › Paste from Other Apps to Allow.",
    "privacy": "This code opens Apple's page for the shortcut; it holds nothing of yours.",
    "back": "‹ Back",
}
NO_PLAN = "There's no plan to copy: Copy for HeavySet sends the plan the Plan tab shows."
CHANGED = "Your plan changed since this opened, so nothing was copied. Open Copy for HeavySet again."
NO_LIFTS = "This plan has no lifts, and a HeavySet routine holds only lifts, so there's nothing to copy."
TOOL = os.path.join(helpers.REPO, "tools", "sample_fixture.py")


def one_line(folder):
    """The plan's folder by its name in HeavySet, never split over two lines."""
    return folder.replace(" ", chr(0xA0))


def code_steps(folder):
    """One code's steps, and where the plan is after them."""
    return [
        "1. On your iPhone, run Send to HeavySet and point it at the code. HeavySet opens.",
        *TAPS,
        f"Your plan is in {one_line(folder)}.",
    ]


def day_steps(first, folder):
    """A code a day's steps: the first code's day by name, and each next day's into the plan's folder."""
    return [
        f"1. On your iPhone, run Send to HeavySet and point it at {first}'s code. HeavySet opens.",
        *TAPS,
        "5. For each next day,\u00a0› shows its code: repeat steps 1\u00a0to\u00a04, but on the folder screen open "
        f"{one_line(folder)}, then Choose.",
        f"Your plan is in {one_line(folder)}.",
    ]


def clipboard():
    """A scratch file wl-copy's stand-in writes, and the env that points it there."""
    clip = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "clipboard")
    return clip, {"VITRUVIAN_WL_COPY": FAKE_COPY, "VITRUVIAN_CLIP_FILE": clip}


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def grid_of(code):
    """The symbol the window paints from a code's runs, its quiet zone checked and taken off."""
    n = code["modules"] - 8
    grid = [[False] * n for _ in range(n)]
    for x, y, w in code["runs"]:
        assert 4 <= x and x + w <= 4 + n and 4 <= y < 4 + n, (x, y, w)
        for c in range(x - 4, x - 4 + w):
            grid[y - 4][c] = True
    return grid


def folder(path):
    """(the plan's place among those accepted that day, the day) from a routine's folder line."""
    m = re.fullmatch(r"/Vitruvian Plan (?:(\d+) )?of ([A-Z][a-z]{2} \d{1,2} \d{4})", path)
    assert m, path
    return int(m.group(1) or 1), m.group(2)


def folder_lines(text):
    """Every line of a text that HeavySet reads as a folder."""
    return [line for line in text.split("\n") if line.startswith("/")]


def overflow_home():
    home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "overflow")
    subprocess.run([sys.executable, "-B", TOOL, home, "--overflow"], check=True, capture_output=True)
    return home


class OneCodeTest(unittest.TestCase):
    """The README sample: three routines, 800 bytes, one code a phone reads off the screen."""

    @classmethod
    def setUpClass(cls):
        cls.home = sample_home()
        cls.out, cls.code = helpers.run(cls.home, "plan-heavyset", "--qr", today=DAY, check=False, raw=True)

    def test_the_text_is_the_routines(self):
        self.assertEqual(self.code, 0, self.out)
        self.assertEqual(self.out["text"], SAMPLE)
        self.assertEqual(broken(self.out["text"]), [])

    def test_one_code_reads_back_to_the_text(self):
        self.assertEqual(self.code, 0, self.out)
        self.assertEqual([c["label"] for c in self.out["codes"]], [""])
        code = self.out["codes"][0]
        text, version = qr_oracle.read(grid_of(code))[:2]
        self.assertEqual(text, SAMPLE.encode("utf-8"))
        self.assertLessEqual(version, 20)
        self.assertEqual(code["modules"], 17 + 4 * version + 8)
        self.assertEqual(self.out["too_long"], "")

    def test_its_folder_is_one_level_in_the_text_and_the_code(self):
        """Round 80g: "/Vitruvian Plan of Nov 27 2026" on every routine, never a folder inside a folder."""
        self.assertEqual(self.code, 0, self.out)
        for text in (self.out["text"], qr_oracle.read(grid_of(self.out["codes"][0]))[0].decode("utf-8")):
            self.assertEqual(folder_lines(text), ["/Vitruvian Plan of Nov 27 2026"] * 3)

    def test_the_panels_words(self):
        self.assertEqual(self.code, 0, self.out)
        o = self.out
        self.assertEqual(
            (o["title"], o["lead"]),
            ("Copy for HeavySet", "Your plan's training days, exactly as HeavySet will read them:"),
        )
        n, day = folder(SAMPLE.split("\n")[1])
        self.assertEqual((n, o["steps"]), (1, code_steps(f"Vitruvian Plan of {day}")))
        self.assertEqual(o.get("no_shortcut"), NO_SHORTCUT)
        self.assertEqual(
            o["another_way"],
            "Or Copy plan, send the text to your iPhone another way, copy it there, open HeavySet and, at the top of "
            "Routines, tap paste.",
        )
        self.assertEqual(o["upgrade"], "Importing needs HeavySet's upgrade: without it, imported routines stay locked.")
        self.assertEqual(o["privacy"], "Vitruvian sends nothing itself: the code holds the text, not a link.")
        self.assertEqual(o["kept"], "Your progression and habits stay in Vitruvian; HeavySet gets the training days.")
        self.assertEqual(o["left_out"], SAMPLE_LEFT_OUT)
        self.assertEqual((o["copy"], o["close"], o["no_lifts"]), ("Copy plan", "Close", ""))
        self.assertEqual((o["previous_name"], o["next_name"]), ("Previous day", "Next day"))

    def test_only_qr_is_a_word(self):
        out, code = helpers.run(self.home, "plan-heavyset", "--text", today=DAY)
        self.assertEqual((code, out.get("error")), (1, "usage: plan-heavyset [--qr]"), out)

    def test_without_qr_no_codes(self):
        out, code = helpers.run(self.home, "plan-heavyset", today=DAY)
        self.assertEqual(code, 0, out)
        self.assertNotIn("codes", out)
        self.assertNotIn("setup", out)
        self.assertEqual(out.get("sha"), self.out.get("sha"))

    @unittest.skipUnless(shutil.which("zbarimg"), "zbarimg isn't installed here")
    def test_zbarimg_reads_the_code_to_the_text(self):
        self.assertEqual(self.code, 0, self.out)
        with tempfile.TemporaryDirectory(dir=os.environ["VITRUVIAN_HOME"]) as scratch:
            path = os.path.join(scratch, "code.png")
            png(grid_of(self.out["codes"][0]), path)
            got = subprocess.run(["zbarimg", "--quiet", "--raw", "-Sbinary", path], capture_output=True, timeout=60)
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertEqual(got.stdout.removesuffix(b"\n"), SAMPLE.encode("utf-8"))


class ShortcutTest(unittest.TestCase):
    """Round 80b: the first time, the shortcut's own code and words; the link is the owner's share, to the letter."""

    @classmethod
    def setUpClass(cls):
        cls.out, _ = helpers.run(sample_home(), "plan-heavyset", "--qr", today=DAY, check=False)
        cls.setup = cls.out.get("setup") or {}

    def test_its_words(self):
        self.assertEqual({k: v for k, v in self.setup.items() if k != "code"}, SETUP)

    def test_the_link_is_the_exact_one_and_kept_in_one_place(self):
        self.assertEqual(getattr(verbs_heavyset, "SHORTCUT_URL", None), SHORTCUT)
        holders = []
        for folder in ("python/vitruvian", "qml", "qml/views", "data", "bin"):
            for name in sorted(os.listdir(os.path.join(helpers.REPO, folder))):
                path = os.path.join(helpers.REPO, folder, name)
                if os.path.isfile(path) and "icloud.com/shortcuts" in read(path):
                    holders.append(f"{folder}/{name}")
        self.assertEqual(holders, ["python/vitruvian/verbs_heavyset.py"])
        self.assertEqual(read(os.path.join(helpers.REPO, holders[0])).count("icloud.com/shortcuts"), 1)

    def test_its_code_reads_back_to_the_link_and_nothing_else(self):
        self.assertIn("code", self.setup)
        self.assertEqual(qr_oracle.read(grid_of(self.setup["code"]))[0], SHORTCUT.encode("utf-8"))

    @unittest.skipUnless(shutil.which("zbarimg"), "zbarimg isn't installed here")
    def test_zbarimg_reads_it_to_the_link(self):
        self.assertIn("code", self.setup)
        with tempfile.TemporaryDirectory(dir=os.environ["VITRUVIAN_HOME"]) as scratch:
            path = os.path.join(scratch, "code.png")
            png(grid_of(self.setup["code"]), path)
            got = subprocess.run(["zbarimg", "--quiet", "--raw", "-Sbinary", path], capture_output=True, timeout=60)
        self.assertEqual((got.returncode, got.stdout.removesuffix(b"\n")), (0, SHORTCUT.encode("utf-8")), got.stderr)


class DayCodesTest(unittest.TestCase):
    """The overflow sample: four days, past a version 20 code, so a code a day, labeled by its day in the plan. Round
    80d: HeavySet puts a code's folder inside the folder picked, and never joins two of one name (the owner's iPhone,
    2026-12-23), so only the first day's code names it."""

    @classmethod
    def setUpClass(cls):
        cls.home = overflow_home()
        cls.today = dt.date.today().isoformat()
        cls.out, cls.code = helpers.run(cls.home, "plan-heavyset", "--qr", today=cls.today, check=False, raw=True)
        # each routine of the plan's text, the folder's line kept only in the first
        cls.parts = [
            part if n == 0 else "\n".join(line for line in part.split("\n") if not line.startswith("/"))
            for n, part in enumerate(re.split(r"\n(?=## )", cls.out.get("text", "")))
        ]

    def test_a_code_a_day(self):
        self.assertEqual(self.code, 0, self.out)
        self.assertGreater(len(self.out["text"].encode("utf-8")), 858)
        self.assertEqual([c["label"] for c in self.out["codes"]], ["Day 1 of 4", "Day 2 of 4", "Day 4 of 4"])

    def test_its_steps_name_the_first_day_and_the_plans_own_folder(self):
        self.assertEqual(self.code, 0, self.out)
        n, day = folder(self.out["text"].split("\n")[1])
        self.assertEqual(n, 1)
        self.assertEqual(self.out["steps"], day_steps("Day 1", f"Vitruvian Plan of {day}"))

    def test_only_the_first_code_names_the_folder(self):
        self.assertEqual(self.code, 0, self.out)
        paths = [folder_lines(qr_oracle.read(grid_of(code))[0].decode("utf-8")) for code in self.out["codes"]]
        self.assertEqual(paths, [[self.out["text"].split("\n")[1]], [], []])
        self.assertEqual(paths[0][0].count("/"), 1)

    def test_copy_plan_names_it_for_every_routine(self):
        """Copied whole and pasted once, from the top: each routine names the folder, as one code's do."""
        self.assertEqual(self.code, 0, self.out)
        self.assertEqual(broken(self.out["text"]), [])
        self.assertEqual(self.out["text"].count("\n/Vitruvian Plan of "), 3)

    def test_each_reads_back_to_its_routine(self):
        self.assertEqual(self.code, 0, self.out)
        self.assertEqual(len(self.parts), len(self.out["codes"]))
        for n, (code, part) in enumerate(zip(self.out["codes"], self.parts, strict=True)):
            with self.subTest(day=code["label"]):
                self.assertEqual(qr_oracle.read(grid_of(code))[0], part.encode("utf-8"))
                self.assertEqual(broken(part, folder=n == 0), [])

    @unittest.skipUnless(shutil.which("zbarimg"), "zbarimg isn't installed here")
    def test_zbarimg_reads_each_day(self):
        self.assertEqual(self.code, 0, self.out)
        with tempfile.TemporaryDirectory(dir=os.environ["VITRUVIAN_HOME"]) as scratch:
            for n, (code, part) in enumerate(zip(self.out["codes"], self.parts, strict=True)):
                path = os.path.join(scratch, f"{n}.png")
                png(grid_of(code), path)
                got = subprocess.run(["zbarimg", "--quiet", "--raw", "-Sbinary", path], capture_output=True, timeout=60)
                self.assertEqual(got.returncode, 0, got.stderr)
                self.assertEqual(got.stdout.removesuffix(b"\n"), part.encode("utf-8"))


class CodesTest(unittest.TestCase):
    """Which codes a plan gets, and its folder, from the rules alone."""

    def setUp(self):
        self.assertIsNotNone(verbs_heavyset, "no Copy for HeavySet")

    PATH = "/Vitruvian Plan of Jan 5 2026"
    LONG = "A. Dumbbell Romanian Deadlift, 10 sets, 12-15 reps, 8 RPE, 10:00 rest"

    def routine(self, day, lines):
        return {"day": day, "title": "Legs", "name": f"Vitruvian Day {day} Legs", "lines": lines}

    def test_one_routine_is_one_code_however_long(self):
        rows = [self.routine(1, [self.LONG] * 12), self.routine(2, [])]
        carried = verbs_heavyset.codes(rows, self.PATH)
        self.assertGreater(len(carried[0]["text"].encode("utf-8")), 858)
        self.assertEqual([c["label"] for c in carried], [""])

    def steps(self, *args):
        try:
            return verbs_heavyset.steps(*args)
        except (AttributeError, TypeError):  # before round 80b, and before 80d's folder in the last step
            return None

    def test_the_first_step_names_the_day_the_panel_opens_on(self):
        """A first day with no lifts has no code: the panel opens on day 2's, the one that names the folder."""
        rows = [self.routine(1, []), *(self.routine(n, [self.LONG] * 12) for n in (2, 3))]
        carried = verbs_heavyset.codes(rows, self.PATH)
        self.assertEqual([c["label"] for c in carried], ["Day 2 of 3", "Day 3 of 3"])
        self.assertEqual([c["text"].split("\n")[1] == self.PATH for c in carried], [True, False])
        named = "Vitruvian Plan of Jan 5 2026"
        self.assertEqual(self.steps(rows, carried, self.PATH), day_steps("Day 2", named))
        self.assertEqual(self.steps(rows, carried[:1], self.PATH), code_steps(named))

    def test_a_second_plan_that_day_has_its_own_folder_in_the_steps(self):
        path = "/Vitruvian Plan 2 of Jan 5 2026"
        rows = [self.routine(n, [self.LONG] * 12) for n in (1, 2)]
        self.assertEqual(
            self.steps(rows, verbs_heavyset.codes(rows, path), path),
            day_steps("Day 1", "Vitruvian Plan 2 of Jan 5 2026"),
        )

    def test_no_lifts_no_code(self):
        self.assertEqual(verbs_heavyset.codes([self.routine(1, [])], self.PATH), [])

    def test_a_text_past_any_code_gets_none_and_says_so(self):
        too_long = (
            "This plan is too long for a code to scan: use Copy plan and send the text to your iPhone another way."
        )
        carried = [{"label": "", "text": "x" * 2954}]
        self.assertEqual(verbs_heavyset.drawn(carried), ([], too_long))
        self.assertEqual(verbs_heavyset.drawn([{"label": "", "text": "x" * 2953}])[1], "")

    def test_a_plans_folder_counts_only_its_own_day(self):
        earlier = {"start_date": "2026-01-04"}
        this = {"start_date": "2026-01-05"}
        for accepted, path in (
            ([earlier, this], "/Vitruvian Plan of Jan 5 2026"),
            ([earlier, this, this], "/Vitruvian Plan 2 of Jan 5 2026"),
        ):
            with (
                self.subTest(path=path),
                mock.patch.object(verbs_heavyset.plan, "accepted_plans", return_value=accepted),
            ):
                self.assertEqual(verbs_heavyset.plan_folder(None, this), path)


class CopyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = sample_home()
        cls.out = helpers.run(cls.home, "plan-heavyset", today=DAY, check=False)[0]

    def test_it_copies_the_text_shown(self):
        clip, env = clipboard()
        out, code = helpers.run(self.home, "plan-heavyset-copy", self.out.get("sha", ""), today=DAY, env=env)
        self.assertEqual((code, out.get("copied"), out.get("said")), (0, True, "Copied the plan."), out)
        self.assertEqual(read(clip), SAMPLE)
        self.assertEqual(read(clip + ".args").split(), ["--sensitive"])

    def test_a_plan_no_longer_shown_is_never_copied(self):
        clip, env = clipboard()
        out, code = helpers.run(self.home, "plan-heavyset-copy", "0123456789abcdef", today=DAY, env=env)
        self.assertEqual((code, out.get("error")), (1, CHANGED), out)
        self.assertFalse(os.path.exists(clip))

    def test_one_word_only(self):
        clip, env = clipboard()
        for args in ((), (self.out.get("sha", ""), "--text")):
            with self.subTest(args=args):
                out, code = helpers.run(self.home, "plan-heavyset-copy", *args, today=DAY, env=env)
                self.assertEqual((code, out.get("error")), (1, "usage: plan-heavyset-copy SHA"), out)
        self.assertFalse(os.path.exists(clip))


class NoPlanTest(unittest.TestCase):
    def test_no_plan_no_text_and_no_folder(self):
        home = helpers.new_home()
        for args in (("plan-heavyset",), ("plan-heavyset", "--qr"), ("plan-heavyset-copy", "0123456789abcdef")):
            with self.subTest(args=args):
                out, code = helpers.run(home, *args)
                self.assertEqual((code, out.get("error")), (1, NO_PLAN), out)
        self.assertFalse(os.path.exists(home))


class PlansTest(unittest.TestCase):
    """Plans of its own: one with no lifts, one a day names, two accepted the same day."""

    @classmethod
    def setUpClass(cls):
        cls.home = coach_home()
        equipment = {**HOME_GYM["equipment"], "rower": True, "outdoor_route": True}
        cls.b = save_profile(cls.home, limits="", equipment=equipment)

    def accept(self, sessions):
        out, _ = check(self.home, valid_plan(self.b, sessions=sessions))
        self.assertTrue(out["ok"], out)
        got, code = helpers.run(self.home, "plan-heavyset", "--qr")
        self.assertEqual(code, 0, got)
        return got

    def test_a_plan_with_no_lifts_says_so(self):
        plank = {"id": "plank", "name": "Plank", "sets": 3, "seconds": 40, "rest_s": 45, "left_s": 10}
        got = self.accept(
            [
                {
                    "name": "Day 1: easy day",
                    "exercises": [
                        {**plank, "workaround": "", "bad_weather": ""},
                        cardio("outdoor_walk", "Outdoor walk", minutes=25, bad_weather="the same time on the rower"),
                    ],
                }
            ]
        )
        self.assertEqual((got["text"], got["no_lifts"], got["codes"]), ("", NO_LIFTS, []))
        clip, env = clipboard()
        out, code = helpers.run(self.home, "plan-heavyset-copy", got.get("sha", ""), env=env)
        self.assertEqual((code, out.get("error")), (1, NO_LIFTS), out)
        self.assertFalse(os.path.exists(clip))

    def test_a_second_plan_the_same_day_gets_its_own_folder(self):
        first = self.accept([{"name": "Day 1: legs", "exercises": [exercise()]}])
        second = self.accept([{"name": "Day 1: legs", "exercises": [exercise(sets=4)]}])
        (n, day), (m, same) = (folder(got["text"].split("\n")[1]) for got in (first, second))
        self.assertEqual((m, same), (n + 1, day))

    def test_no_record_value_reaches_the_text(self):
        limits = "The quokka bar feels odd on Tuesdays."
        note = "Bench 185 for 5. Rows on a wombat machine."
        b = save_profile(self.home, limits=limits, experience={"level": "3+", "note": note})
        p = valid_plan(b, sessions=[{"name": "Day 1: legs", "exercises": [exercise(cue="brace, then sit down")]}])
        out, _ = check(self.home, p)
        self.assertTrue(out["ok"], out)
        got, code = helpers.run(self.home, "plan-heavyset")
        self.assertEqual(code, 0, got)
        for marker in ("quokka", "wombat", "185", "brace", HOME_GYM["where"]["place"], p["food"], p["summary"]):
            with self.subTest(marker=marker[:30]):
                self.assertNotIn(marker, got["text"])
        for habit in p["habits"]:
            self.assertNotIn(habit, got["text"])


if __name__ == "__main__":
    unittest.main()
