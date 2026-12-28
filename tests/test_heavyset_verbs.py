"""Copy for HeavySet's verbs (round 80, item 121): plan-heavyset says the shown plan's routines, its panel's words and,
with --qr, the codes to scan, each read back to the exact text by the tests' own reader and, where it is installed, by
zbarimg; plan-heavyset-copy puts that text on the clipboard, only while the plan still builds it. They read and write
nothing else, and nothing leaves this computer: the clipboard is wl-copy's stand-in. Every value is synthetic."""

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import helpers
import qr_oracle
from test_coach import HOME_GYM, cardio, check, coach_home, exercise, save_profile, valid_plan
from test_heavyset import SAMPLE, SAMPLE_LEFT_OUT, SHORT, broken
from test_liftosaur import DAY, FAKE_COPY, sample_home
from test_qr import png
from vitruvian import heavyset, plan, store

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
TOOL = os.path.join(helpers.REPO, "tools", "sample_fixture.py")


def one_line(folder):
    """The plan's folder by its name in HeavySet, never split over two lines."""
    return folder.replace(" ", chr(0xA0))


def turn_on(number, *names):
    """The step for timed work, numbered after the import's own (round 80i): HeavySet's own switch, for each of these
    exercises that is new there, where it is, and what its line shows until it is on."""
    said = f"{names[0]}, if it's"
    if len(names) > 1:
        said = f"each of {', '.join(names[:-1])} and {names[-1]} that's"
    return (
        f"{number}. Once for {said} new to your HeavySet: in Exercises, the fourth tab, open it and turn on "
        "Timed\u00a0Exercise, which stays on for later plans. Until you do, its line shows Reps with no number; its "
        "seconds came in with the sets and any rest, and show once it's on."
    )


def code_steps(folder, *timed):
    """One code's steps, the switch as the fifth when it has timed work, and last where the plan is."""
    return [
        "1. On your iPhone, run Send to HeavySet and point it at the code. HeavySet opens.",
        *TAPS,
        *([turn_on(5, *timed)] if timed else []),
        f"Your plan is in {one_line(folder)}.",
    ]


def day_steps(first, folder, *timed):
    """A code a day's steps: the first code's day by name, each next day's into the plan's folder, the switch as the
    sixth when the plan has timed work, and last where the plan is."""
    return [
        f"1. On your iPhone, run Send to HeavySet and point it at {first}'s code. HeavySet opens.",
        *TAPS,
        "5. For each next day,\u00a0› shows its code: repeat steps 1\u00a0to\u00a04, but on the folder screen open "
        f"{one_line(folder)}, then Choose.",
        *([turn_on(6, *timed)] if timed else []),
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
    """(the plan's place among those sent that day, the day) from a routine's folder line."""
    m = re.fullmatch(r"/Vitruvian Plan (?:(\d+) )?of ([A-Z][a-z]{2} \d{1,2} \d{4})", path)
    assert m, path
    return int(m.group(1) or 1), m.group(2)


def folder_lines(text):
    """Every line of a text that HeavySet reads as a folder."""
    return [line for line in text.split("\n") if line.startswith("/")]


def short_home():
    """The shipped sample on the README's day: a hold, a finishing row and a rowing day, and still one code."""
    home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "short")
    env = {**os.environ, "VITRUVIAN_TODAY": DAY}
    env.pop("VITRUVIAN_NOW", None)
    subprocess.run([sys.executable, "-B", TOOL, home, "--today", DAY], check=True, capture_output=True, env=env)
    return home


def overflow_home():
    home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "overflow")
    subprocess.run([sys.executable, "-B", TOOL, home, "--overflow"], check=True, capture_output=True)
    return home


class OneCodeTest(unittest.TestCase):
    """The shipped sample: three routines, timed work in each, 734 bytes, one code a phone reads off the screen."""

    @classmethod
    def setUpClass(cls):
        cls.home = short_home()
        cls.out, cls.code = helpers.run(cls.home, "plan-heavyset", "--qr", today=DAY, check=False, raw=True)

    def test_the_text_is_the_routines(self):
        self.assertEqual(self.code, 0, self.out)
        self.assertEqual(self.out["text"], SHORT)
        self.assertEqual(broken(self.out["text"]), [])

    def test_one_code_reads_back_to_the_text(self):
        self.assertEqual(self.code, 0, self.out)
        self.assertEqual([c["label"] for c in self.out["codes"]], [""])
        code = self.out["codes"][0]
        text, version = qr_oracle.read(grid_of(code))[:2]
        self.assertEqual(text, SHORT.encode("utf-8"))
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
        n, day = folder(SHORT.split("\n")[1])
        # round 80h: each timed exercise once, by the name its line has, in the plan's order; round 80i: the fifth step
        timed = ("Rowing", "Plank", "Rowing Intervals")
        self.assertEqual((n, o["steps"]), (1, code_steps(f"Vitruvian Plan of {day}", *timed)))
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
        self.assertEqual((o["copy"], o["close"]), ("Copy plan", "Close"))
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
        self.assertEqual(got.stdout.removesuffix(b"\n"), SHORT.encode("utf-8"))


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
        self.assertEqual([c["label"] for c in self.out["codes"]], [f"Day {n} of 4" for n in (1, 2, 3, 4)])

    def test_its_steps_name_the_first_day_and_the_plans_own_folder(self):
        self.assertEqual(self.code, 0, self.out)
        n, day = folder(self.out["text"].split("\n")[1])
        self.assertEqual(n, 1)
        self.assertEqual(
            self.out["steps"], day_steps("Day 1", f"Vitruvian Plan of {day}", "Rowing", "Rowing Intervals")
        )

    def test_only_the_first_code_names_the_folder(self):
        self.assertEqual(self.code, 0, self.out)
        paths = [folder_lines(qr_oracle.read(grid_of(code))[0].decode("utf-8")) for code in self.out["codes"]]
        self.assertEqual(paths, [[self.out["text"].split("\n")[1]], [], [], []])
        self.assertEqual(paths[0][0].count("/"), 1)

    def test_copy_plan_names_it_for_every_routine(self):
        """Copied whole and pasted once, from the top: each routine names the folder, as one code's do."""
        self.assertEqual(self.code, 0, self.out)
        self.assertEqual(broken(self.out["text"]), [])
        self.assertEqual(self.out["text"].count("\n/Vitruvian Plan of "), 4)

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

    def routine(self, day, lines, timed=()):
        return {"day": day, "title": "Legs", "name": f"Vitruvian Day {day} Legs", "lines": lines, "timed": list(timed)}

    def test_one_routine_is_one_code_however_long(self):
        rows = [self.routine(1, [self.LONG] * 12)]
        carried = verbs_heavyset.codes(rows, self.PATH)
        self.assertGreater(len(carried[0]["text"].encode("utf-8")), 858)
        self.assertEqual([c["label"] for c in carried], [""])

    def test_the_whole_plan_is_one_code_up_to_version_20(self):
        """858 bytes, the most a version 20 code holds, are one code; a byte more is a code a day."""
        for size, labels in ((858, [""]), (859, ["Day 1 of 2", "Day 2 of 2"])):
            with self.subTest(size=size):
                rows = [self.routine(n, [self.LONG] * 4) for n in (1, 2)]
                short = size - len(heavyset.text(rows, self.PATH).encode("utf-8"))
                self.assertGreater(short, 0)
                rows[1]["name"] += "s" * short
                self.assertEqual([c["label"] for c in verbs_heavyset.codes(rows, self.PATH)], labels)

    def steps(self, *args):
        try:
            return verbs_heavyset.steps(*args)
        except (AttributeError, TypeError):  # before round 80b, and before 80d's folder in the last step
            return None

    def test_timed_work_adds_the_switch_as_the_next_step(self):
        """Round 80h: each timed exercise once, by the name its line has, whichever days it is on; no step with none.
        Round 80i: numbered after the import's own, 5 for one code, 6 for a code a day, and where the plan is last."""
        one = [self.routine(1, [self.LONG], ["Plank"])]
        named = "Vitruvian Plan of Jan 5 2026"
        carried = verbs_heavyset.codes(one, self.PATH)
        self.assertEqual(self.steps(one, carried, self.PATH), code_steps(named, "Plank"))
        days = [
            self.routine(1, [self.LONG] * 12, ["Plank", "Rowing"]),
            self.routine(2, [self.LONG] * 12),
            self.routine(3, [self.LONG] * 12, ["Rowing", "Sled Push", "Plank"]),
        ]
        carried = verbs_heavyset.codes(days, self.PATH)
        self.assertEqual(
            self.steps(days, carried, self.PATH), day_steps("Day 1", named, "Plank", "Rowing", "Sled Push")
        )
        lifts = [self.routine(n, [self.LONG] * 12) for n in (1, 2)]
        self.assertEqual(
            self.steps(lifts, verbs_heavyset.codes(lifts, self.PATH), self.PATH), day_steps("Day 1", named)
        )

    def test_a_second_plan_that_day_has_its_own_folder_in_the_steps(self):
        path = "/Vitruvian Plan 2 of Jan 5 2026"
        rows = [self.routine(n, [self.LONG] * 12) for n in (1, 2)]
        self.assertEqual(
            self.steps(rows, verbs_heavyset.codes(rows, path), path),
            day_steps("Day 1", "Vitruvian Plan 2 of Jan 5 2026"),
        )

    def test_a_text_past_any_code_gets_none_and_says_so(self):
        too_long = (
            "This plan is too long for a code to scan: use Copy plan and send the text to your iPhone another way."
        )
        carried = [{"label": "", "text": "x" * 2954}]
        self.assertEqual(verbs_heavyset.drawn(carried), ([], too_long))
        self.assertEqual(verbs_heavyset.drawn([{"label": "", "text": "x" * 2953}])[1], "")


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
    """Plans of its own: one of nothing but timed work, one a day names."""

    @classmethod
    def setUpClass(cls):
        cls.home = coach_home()
        equipment = {**HOME_GYM["equipment"], "rower": True, "outdoor_route": True}
        cls.b = save_profile(cls.home, limits="", equipment=equipment)

    def test_a_plan_with_no_lifts_goes_too(self):
        """Round 80h: every exercise goes, so a plan of holds and cardio is a routine like any other."""
        plank = {"id": "plank", "name": "Plank", "sets": 3, "seconds": 40, "rest_s": 45, "left_s": 10}
        exercises = [
            {**plank, "workaround": "", "bad_weather": ""},
            cardio("outdoor_walk", "Outdoor walk", minutes=25, bad_weather="the same time on the rower"),
        ]
        out, _ = check(self.home, valid_plan(self.b, sessions=[{"name": "Day 1: easy day", "exercises": exercises}]))
        self.assertTrue(out["ok"], out)
        got, code = helpers.run(self.home, "plan-heavyset", "--qr", raw=True)
        self.assertEqual(code, 0, got)
        name, path, *lines = (got["text"] or "\n").split("\n")
        self.assertEqual(name, "## Vitruvian Day 1 Easy day")
        self.assertRegex(path, r"^/Vitruvian Plan of ")
        self.assertEqual(lines, ["A. Plank, 3 sets, 40 seconds, 0:45 rest", "B. Outdoor Walk, 1 set, 1500 seconds"])
        self.assertEqual(got["steps"][-2], turn_on(5, "Plank", "Outdoor Walk"))
        self.assertIn("steady cardio's pace and the bad-weather swaps; they stay in your plan.", got["left_out"])
        self.assertEqual([qr_oracle.read(grid_of(c))[0].decode() for c in got["codes"]], [got["text"]])
        clip, env = clipboard()
        out, code = helpers.run(self.home, "plan-heavyset-copy", got["sha"], env=env)
        self.assertEqual((code, out.get("copied")), (0, True), out)
        self.assertEqual(read(clip), got["text"])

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


class SentTest(unittest.TestCase):
    """Round 80h: the folder's number counts the plans the person sent that day, a code shown or Copy plan, never the
    rewrites an agent made on the way: twenty of those once made a day's one plan "Vitruvian Plan 20 of …"."""

    @classmethod
    def setUpClass(cls):
        cls.accepted = coach_home()
        b = save_profile(cls.accepted, limits="", equipment=HOME_GYM["equipment"])
        out, _ = check(cls.accepted, valid_plan(b, sessions=[{"name": "Day 1: legs", "exercises": [exercise()]}]))
        assert out["ok"], out
        cls.day = plan.current(store.Store(cls.accepted))["start_date"]

    def setUp(self):
        """One plan accepted, the day's first."""
        self.home = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sent")
        shutil.copytree(self.accepted, self.home)
        self.kept = store.Store(self.home)
        self.rewrites = 0

    def rewrite(self):
        """Another plan accepted that day, a minute on, as the agent's own rewrites are."""
        self.rewrites += 1
        p = plan.current(self.kept)
        at = dt.datetime.fromisoformat(p["accepted_at"]) + dt.timedelta(minutes=1)
        p["accepted_at"] = at.isoformat(timespec="seconds")
        p["sessions"][0]["exercises"][0]["rest_s"] = 60 + self.rewrites
        plan.save(self.kept, p)

    def panel(self):
        """(the folder's number, the text's fingerprint) as the panel shows them."""
        got, code = helpers.run(self.home, "plan-heavyset", "--qr", raw=True)
        self.assertEqual(code, 0, got)
        paths = set(folder_lines(got["text"]))
        self.assertEqual(len(paths), 1, paths)
        n, day = folder(paths.pop())
        named = f"Vitruvian Plan {n} of {day}" if n > 1 else f"Vitruvian Plan of {day}"
        self.assertEqual(got["steps"][4], f"Your plan is in {one_line(named)}.")
        return n, got["sha"]

    def send(self, sha):
        """What the window runs once the panel shows a code."""
        out, code = helpers.run(self.home, "plan-heavyset-sent", sha, check=False)
        self.assertEqual((code, out), (0, {"ok": True}))

    def test_twenty_rewrites_never_sent_then_one_sent_has_no_number(self):
        for _ in range(20):
            self.rewrite()
        self.assertEqual(len(plan.accepted_plans(self.kept)), 21)
        n, sha = self.panel()
        self.assertEqual(n, 1)
        self.send(sha)
        self.assertEqual(self.panel(), (1, sha))

    def test_the_next_one_sent_that_day_is_the_second(self):
        self.send(self.panel()[1])
        # three rewrites, only the last sent: the second, not the fourth
        for _ in range(3):
            self.rewrite()
        n, sha = self.panel()
        self.assertEqual(n, 2)
        # shown twice, sent once; the same plan opened again keeps its number
        self.send(sha)
        self.send(sha)
        self.assertEqual(self.panel(), (2, sha))
        self.rewrite()
        self.assertEqual(self.panel()[0], 3)

    def test_reading_it_sends_nothing(self):
        """The panel's text is built before a code is on the screen, and an agent may read it."""
        self.panel()
        self.panel()
        self.assertNotIn("preferences.json", os.listdir(self.home))
        self.rewrite()
        self.assertEqual(self.panel()[0], 1)

    def test_copy_plan_sends_it(self):
        clip, env = clipboard()
        n, sha = self.panel()
        out, code = helpers.run(self.home, "plan-heavyset-copy", sha, env=env)
        self.assertEqual((n, code, out.get("copied")), (1, 0, True), out)
        self.rewrite()
        self.assertEqual(self.panel()[0], 2)

    def test_a_copy_that_failed_sends_nothing(self):
        out, code = helpers.run(
            self.home, "plan-heavyset-copy", self.panel()[1], env={"VITRUVIAN_WL_COPY": "/usr/bin/false"}
        )
        self.assertEqual((code, out.get("error")), (1, "Copying to the clipboard failed."), out)
        self.rewrite()
        self.assertEqual(self.panel()[0], 1)

    def test_a_plan_no_longer_shown_is_not_counted(self):
        sha = self.panel()[1]
        self.rewrite()
        out, code = helpers.run(self.home, "plan-heavyset-sent", sha, check=False)
        self.assertEqual(
            (code, out.get("error")),
            (1, "Your plan changed since this opened, so this one isn't counted as sent."),
        )
        for args in ((), (sha, "--qr")):
            out, code = helpers.run(self.home, "plan-heavyset-sent", *args, check=False)
            self.assertEqual((code, out.get("error")), (1, "usage: plan-heavyset-sent SHA"), out)
        self.assertEqual(self.panel()[0], 1)

    def test_another_days_plans_start_over_and_the_other_settings_stay(self):
        helpers.run(self.home, "zoom", "in")
        self.send(self.panel()[1])
        path = os.path.join(self.home, "preferences.json")
        kept = json.loads(read(path))
        self.assertEqual((kept.get("zoom_percent"), len(kept["heavyset_sent"]["plans"])), (110, 1))
        kept["heavyset_sent"]["day"] = "2020-01-01"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(kept, f)
        n, sha = self.panel()
        self.assertEqual(n, 1)
        self.send(sha)
        now = json.loads(read(path))
        self.assertNotEqual(now["heavyset_sent"]["day"], "2020-01-01")
        self.assertEqual((now.get("zoom_percent"), len(now["heavyset_sent"]["plans"])), (110, 1))

    def test_a_settings_file_of_another_shape_counts_as_none_sent(self):
        for sent in ("x", 3, [], {}, {"day": 1, "plans": ["a"]}, {"plans": ["a"]}):
            with self.subTest(sent=sent):
                with open(os.path.join(self.home, "preferences.json"), "w", encoding="utf-8") as f:
                    json.dump({"heavyset_sent": sent}, f)
                self.assertEqual(self.panel()[0], 1)

    def test_no_plan_nothing_sent(self):
        home = helpers.new_home()
        out, code = helpers.run(home, "plan-heavyset-sent", "0123456789abcdef", check=False)
        self.assertEqual((code, out.get("error")), (1, NO_PLAN), out)
        self.assertFalse(os.path.exists(home))


if __name__ == "__main__":
    unittest.main()
