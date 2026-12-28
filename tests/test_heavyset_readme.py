"""Round 80b: what the README and the changelog say of HeavySet is what the owner's iPhone showed on 2026-12-21. The
shortcut's link is the engine's own, its four actions in the order that works, the paste button is the person's tap, and
nothing in the repo says HeavySet takes the routines by itself. Round 80c: HeavySet has no fixed list of exercise names,
so nothing promises a match. Round 80d: where to paste, a later day's code too, and the check of it on 2026-12-23. Round
80e: the README's steps are the panel's own, word for word, under a heading of their own with the iPhone's screens.
Round 80g: a plan's folder is one level deep, and nothing names it inside another; the pictures show it so. Round 80h:
timed work goes too, its switch in HeavySet named as the panel names it, and a folder's number counts plans sent. Round
80i: that switch is the next numbered step, with a picture of its own, and what a routine's list shows is said."""

import json
import os
import re
import shutil
import subprocess
import unittest

import helpers
from test_hae_readme import flat, readme, section
from test_heavyset import MOST, SAMPLE
from test_heavyset import NAMES as PLAIN
from test_heavyset_verbs import SHORTCUT, code_steps, day_steps, turn_on
from test_readme_images import IMG, png_size_and_chunks
from vitruvian import heavyset

ACTIONS = "Scan QR or Barcode, Get Text from Input, Copy to Clipboard, Open App (HeavySet)"
ALLOW = "set Settings › Apps › HeavySet › Paste from Other Apps to Allow"
FOLDER = (
    "HeavySet adds the plan's folder from wherever you paste, so paste from the top of Routines, and for later days "
    "open the plan's folder on the folder screen."
)
PANEL_PNG = "docs/readme/heavyset.png"
STEPS_PNG = "docs/readme/heavyset-steps.png"
TIMED_PNG = "docs/readme/heavyset-timed.png"
# the sample plan's timed exercises, as its lines name them
TIMED = ("Plank", "Rowing", "Rowing Intervals")
# the switch's line before it was a numbered step, as 0.1.30 said it
SWITCH_80H = (
    "Once: in HeavySet › Exercises, open Plank, Rowing and Rowing Intervals and turn on Timed Exercise. Their seconds "
    "then show."
)
NEXT_DAYS = (
    "for each next day, › shows its code; paste it the same way, but on the folder screen open the plan's folder, then "
)
NAMES = (
    "HeavySet has no fixed list of exercise names, so Vitruvian sends plain names such as Bench Press and Leg Press."
)
MERGE = (
    "If your HeavySet already has a lift under another name, the import adds it as a new exercise: open either one and "
    "use Merge & Replace Exercise to join them."
)
# round 80's claim, in two halves so this file isn't one of its holders: HeavySet asking by itself, or a button named
# Import to tap first: it is only ever the fourth step, after the paste (round 80e). Words split over a comment's or a
# quote's lines count
CLAIMS = (r"offers?[\s#>]+to[\s#>]+" + "install", r"(?<!4\. )tap[\s#>]+\**" + r"Import\b")
# round 80b's promise of a match, in halves likewise. The decisions and the ledger keep it as what was said then
PROMISES = (r"built-in[\s#>]+" + r"list\b", r"none[\s#>]+(?:is|confirmed)[\s#>]+" + r"yet\b")
RECORDS = (os.path.join("docs", "decisions.md"), os.path.join("docs", "findings-ledger.md"))
# the folder's name before round 80g, inside one for every plan, in halves likewise
NESTED = r"Vitruvian\W{0,4}[›/]\W{0,4}" + r"Plan\b"
FOLDERS = ("agents", "data", "docs", "python/vitruvian", "qml", "tests", "tools")
TEXT = (".md", ".py", ".qml", ".js", ".json", ".sh", ".txt")


def changelog(version):
    with open(os.path.join(helpers.REPO, "CHANGELOG.md"), encoding="utf-8") as f:
        text = f.read()
    return flat(text.split(f"## {version} ", 1)[1].split("\n## ", 1)[0])


def texts():
    """(path, text) of each text file the repo keeps for a person or the window to read."""
    top = [n for n in os.listdir(helpers.REPO) if n.endswith(".md")]
    paths = [os.path.join(helpers.REPO, n) for n in top]
    for folder in FOLDERS:
        for root, _, names in os.walk(os.path.join(helpers.REPO, folder)):
            paths += [os.path.join(root, n) for n in names if n.endswith(TEXT)]
    for path in paths:
        with open(path, encoding="utf-8") as f:
            yield os.path.relpath(path, helpers.REPO), f.read()


class ClaimsTest(unittest.TestCase):
    def test_nothing_says_heavyset_takes_the_routines_by_itself(self):
        found = [(path, m.group(0)) for path, text in texts() for c in CLAIMS for m in re.finditer(c, text, re.I)]
        self.assertEqual(found, [])

    def test_nothing_promises_a_match_to_heavysets_names(self):
        found = [
            (path, m.group(0))
            for path, text in texts()
            if path not in RECORDS
            for c in PROMISES
            for m in re.finditer(c, text, re.I)
        ]
        self.assertEqual(found, [])

    def test_nothing_names_the_folder_inside_another(self):
        found = [(path, m.group(0)) for path, text in texts() if path not in RECORDS for m in re.finditer(NESTED, text)]
        self.assertEqual(found, [])


class ReadmeTest(unittest.TestCase):
    def setUp(self):
        text = readme()
        start = text.find("**HeavySet** is a lifting app for iPhone only:")
        self.heavyset = flat(text[start : text.index("\n### ", start)])
        # the walkthrough alone, as a person reads it: no bold marks, the steps still line by line
        self.walk = text[text.find("#### HeavySet, step by step\n") :].split("To build the shortcut", 1)[0]
        self.leaves = flat(section(text, "What leaves your computer"))

    def test_the_steps_are_the_panels_own(self):
        """Round 80e: the README reads as the window does, so a step changed in one is changed in both."""
        self.assertTrue(self.walk.startswith("#### HeavySet, step by step"), "no walkthrough of its own")
        said = flat(self.walk.replace("**", ""))
        folder = "Vitruvian Plan of Dec 21 2026"
        one, days = (
            [flat(step) for step in steps] for steps in (code_steps(folder), day_steps("Day 1", folder, *TIMED))
        )
        self.assertIn(" ".join(one[:4]), said)
        self.assertIn(f"gets a code a day, with ‹ and › between them, and one more step: {days[4]}", said)
        # round 80i: the sample's own six numbers in the panel's order, then where its plan is
        at = [said.find(step) for step in (one[0], *days[1:])]
        self.assertGreaterEqual(at[0], 0)
        self.assertEqual(at, sorted(set(at)))
        self.assertIn(FOLDER, said)

    def test_the_switch_for_timed_work_is_the_panels_next_step(self):
        """Round 80i: the sample's sixth, with its own timed exercises, then where the plan is."""
        said = flat(self.walk.replace("**", ""))
        self.assertIn(
            "the last step is a switch in HeavySet, the fifth with one code and the sixth with a code a day.", said
        )
        self.assertIn(f"{flat(turn_on(6, *TIMED))} Your plan is in Vitruvian Plan of Dec 21 2026.", said)
        self.assertNotIn(SWITCH_80H, said)

    def test_what_a_routines_list_shows_and_whose_switch_it_is(self):
        """Round 80i, items 157 and 158: the owner's iPhone on 2026-12-28."""
        said = flat(self.walk)
        for line in (
            'In a routine\'s list, a timed exercise shows "Reps -" even with the switch on: open it to see its '
            "seconds.",
            "so one you turned on before comes in with its seconds showing.",
            "A move done on each side is an exercise of its own in HeavySet, with its own switch: Side Plank Each Side "
            "isn't Side Plank.",
        ):
            with self.subTest(line=line[:40]):
                self.assertIn(line, said)

    def test_how_timed_work_goes(self):
        """Round 80h: each kind as its line says it, and what stays in the plan by the panel's own words."""
        for said in (
            "A hold or a carry comes in with its sets, seconds and rest; one done on each side is one line, and its "
            "seconds are for each side.",
            "Intervals are a set for each round, the hard piece its seconds and the easy piece its rest.",
            "Steady cardio is one set of its whole time in seconds: 30 minutes is 1800.",
            "Cues, gear, each day's time, a hold's seconds in reserve and steady cardio's pace stay in your plan",
        ):
            with self.subTest(said=said[:40]):
                self.assertIn(said, self.heavyset)
        self.assertIn(f"A. {PLAIN['rower_steady']}, 1 set, 1800 seconds", SAMPLE)
        self.assertIn("each day's exercises, sets, reps or seconds, effort and rests; no cue, gear,", self.leaves)

    def test_allow_paste_is_skipped_by_the_setting(self):
        self.assertIn(
            "iOS asks for **Allow Paste** at each import while Paste from Other Apps is set to Ask; set to Allow, it "
            "never asks, and step 3 is gone.",
            flat(self.walk),
        )

    def test_the_picture_comes_before_the_steps_and_says_each_screen(self):
        alts = {src: alt for src, _, alt in IMG.findall(self.walk)}
        self.assertEqual([src for src in alts if src != TIMED_PNG], [STEPS_PNG])
        self.assertLess(self.walk.index(STEPS_PNG), self.walk.index("1. On your iPhone"))
        order = ("sample plan", "a ring on the paste button", "a ring on Allow Paste", "a ring on Import")
        order += ("a ring on Choose", "the folder Vitruvian Plan of Dec 21 2026", "its three routines")
        at = [alts[STEPS_PNG].find(words) for words in order]
        self.assertEqual(at, sorted(at))
        self.assertGreaterEqual(at[0], 0, alts[STEPS_PNG])

    def test_the_picture_is_two_rows_of_three_screens(self):
        """Round 80g: six screens of one size, the last two the plan's folder and its routines."""
        alt = next(alt for src, _, alt in IMG.findall(self.walk) if src == STEPS_PNG)
        self.assertIn("six screens in order", alt)
        wide, tall, _ = png_size_and_chunks(os.path.join(helpers.REPO, STEPS_PNG))
        self.assertEqual((wide, tall), (1680, 2352))

    def test_the_switchs_picture_comes_before_its_step_and_says_it_is_a_test(self):
        """Round 80i: three screens in one row, each as wide as the steps', of one exercise that isn't the sample's."""
        alt = next((alt for src, _, alt in IMG.findall(self.walk) if src == TIMED_PNG), "")
        order = (
            "three screens in order",
            "a farmer carry from a test, not from the sample plan",
            "Reps with no number",
        )
        order += ("a ring on the Timed Exercise switch", "Secs, 40")
        at = [alt.find(words) for words in order]
        self.assertGreaterEqual(min(at), 0, alt)
        self.assertEqual(at, sorted(at))
        before, after = self.walk.split(TIMED_PNG, 1)
        self.assertIn(
            "The screens show one exercise, a farmer carry from a test that isn't in the sample plan: its line before, "
            "the switch and its line after. The same goes for each exercise the step names.",
            flat(before),
        )
        self.assertTrue(after.split("\n\n", 1)[1].startswith("6. Once for each of Plank,"), after[:900])
        self.assertEqual(png_size_and_chunks(os.path.join(helpers.REPO, TIMED_PNG))[:2], (1680, 1279))
        self.assertNotIn("Farmer Carry", SAMPLE)

    @unittest.skipUnless(shutil.which("zbarimg"), "zbarimg isn't installed here")
    def test_the_panels_picture_holds_the_sample_plans_first_day(self):
        """The code a reader scans off the README: with its timed work the sample is a code a day (round 80h), Day 1's
        first, the folder's line in it."""
        got = subprocess.run(
            ["zbarimg", "--quiet", "--raw", "-Sbinary", os.path.join(helpers.REPO, PANEL_PNG)],
            capture_output=True,
            timeout=60,
        )
        first = SAMPLE.replace("Nov 27 2026", "Dec 21 2026").split("\n## ")[0]
        self.assertEqual(got.stdout.decode().removesuffix("\n"), first)

    def test_the_picture_of_the_panel_leads_to_the_steps(self):
        text = readme()
        window = text[text.index("## The window, with sample data") : text.index("## What it needs")]
        self.assertIn("[HeavySet, step by step](#heavyset-step-by-step)", window)
        self.assertIn("\n#### HeavySet, step by step\n", text)

    def test_the_route_is_the_shortcut_then_the_paste_button(self):
        self.assertIn(f"[Send to HeavySet]({SHORTCUT})", self.heavyset)
        self.assertIn("**First time? Add the shortcut ›**", self.heavyset)
        self.assertIn("open HeavySet and, at the top of Routines, tap paste.", self.heavyset)
        self.assertIn(f"four actions in this order: {ACTIONS}.", self.heavyset)
        self.assertIn("Importing needs HeavySet's upgrade", self.heavyset)

    def test_what_was_checked_on_a_real_iphone(self):
        self.assertIn(
            "Checked on a real iPhone, HeavySet upgraded. On 2026-12-21 the sample plan's lifts came in as three "
            "routines in order, every exercise with the right sets and reps; Bench Press, opened, had 4 sets, 6–8 "
            "reps, 2:00 rest and RPE 8.",
            self.heavyset,
        )
        self.assertIn(
            "A code a day was checked on 2026-12-23: Day 2's routine, pasted with the plan's folder opened on the "
            "folder screen, landed beside Day 1's. On 2026-12-25 the sample plan came in as one folder at the top of "
            "Routines, Vitruvian Plan of Dec 21 2026, with its three routines. The steps' screens are from that "
            "iPhone, on those last two days. On 2026-12-27 timed work came in too: rowing intervals, a farmer carry "
            "and a kettlebell carry had their sets and rest at once, and with Timed Exercise turned on after the "
            "import the routine showed the 40 seconds beside its 1:00 rest. On 2026-12-28 a sample plan's plank, "
            "steady rowing and rowing intervals each showed their seconds with the switch on, and in a later import "
            "an exercise turned on before showed its seconds at once.",
            self.heavyset,
        )

    def test_the_steps_picture_says_it_is_from_before_timed_work(self):
        self.assertIn(
            "It was made before Vitruvian sent timed work, so the plan's plank and its Day 4, Rowing, aren't in it.",
            flat(self.walk),
        )

    def test_the_folders_name_and_what_heavyset_never_joins(self):
        """Round 80g: one level, the name the export writes, a second plan's too; round 80h: a second one sent."""
        first, second = (heavyset.folder("2026-12-21", nth).removeprefix("/") for nth in (1, 2))
        self.assertIn(
            f'one folder of their own at the top of Routines, named for the day the plan starts ("{first}"; the next '
            f'plan you send that day is "{second}")',
            self.heavyset,
        )
        self.assertIn(
            "A plan counts as sent once its panel shows a code or you copy it, never for being written.", self.heavyset
        )
        self.assertIn(
            "HeavySet never joins two folders of the same name: the same plan pasted twice is there twice.",
            self.heavyset,
        )

    def test_a_routines_name_is_said_with_its_limit(self):
        said = re.search(r"A routine is named for its day, \"(.+?)\", in (\d+) characters at most", self.heavyset)
        self.assertIsNotNone(said)
        self.assertEqual(int(said[2]), MOST)
        self.assertIn(f"## {said[1]}", SAMPLE)

    def test_what_leaves_says_apple_hosts_only_the_shortcut(self):
        self.assertIn(
            "The Send to HeavySet shortcut runs on your iPhone, and Apple hosts only the shortcut, never your plan; "
            "the code that adds it opens Apple's page for the shortcut and holds nothing of yours.",
            self.leaves,
        )
        self.assertIn("HeavySet gets the routines when you paste them into it.", self.leaves)


class ChangelogTest(unittest.TestCase):
    def test_the_entry_gives_the_shortcuts_route(self):
        entry = changelog("0.1.26")
        for said in (
            SHORTCUT,
            ACTIONS,
            ALLOW,
            "at the top of Routines you tap the paste button, then Import and Choose",
            f"A plan too long for one code gets a code a day: {NEXT_DAYS}Choose. {FOLDER}",
            "With a code a day, checked on Dec 23, Day 2's routine landed beside Day 1's in the plan's folder.",
        ):
            with self.subTest(said=said[:40]):
                self.assertIn(said, entry)
        self.assertIn(
            "Checked on a real iPhone: the sample plan came in as a folder of its own, dated Dec 21 2026,", entry
        )

    def test_the_next_entry_names_the_walkthrough_and_the_setting(self):
        with open(os.path.join(helpers.REPO, "CHANGELOG.md"), encoding="utf-8") as f:
            entry = changelog("0.1.27") if "## 0.1.27 " in f.read() else ""
        for said in ("every tap on your iPhone", ALLOW, "HeavySet, step by step"):
            with self.subTest(said=said):
                self.assertIn(said, entry)

    def test_the_timed_works_entry_says_it_goes_the_switch_and_the_number(self):
        """Round 80h."""
        with open(os.path.join(helpers.REPO, "CHANGELOG.md"), encoding="utf-8") as f:
            entry = changelog("0.1.30") if "## 0.1.30 " in f.read() else ""
        for said in (
            "Every exercise in your plan now reaches HeavySet, not only the lifts.",
            f"For the sample plan: {SWITCH_80H}",
            "a rewrite you never sent no longer counts.",
        ):
            with self.subTest(said=said[:40]):
                self.assertIn(said, entry)

    def test_the_newest_entry_says_the_switch_is_a_numbered_step(self):
        """Round 80i: the sample's own step in full, that it stays on, and that what is sent is as it was."""
        with open(os.path.join(helpers.REPO, "CHANGELOG.md"), encoding="utf-8") as f:
            entry = changelog("0.1.31") if "## 0.1.31 " in f.read() else ""
        for said in (
            f"For the sample plan: {flat(turn_on(6, *TIMED))}",
            "the switch stays on, so a later plan's timed exercise shows its seconds at once.",
            'even with the switch on, a routine\'s list shows "Reps -"',
            "a bug HealthyApps has confirmed and plans to fix, so Summary is the one to use for sleep.",
            "HealthyApps gave Vitruvian's developer a free license for testing the import.",
            "What Vitruvian sends to HeavySet hasn't changed",
        ):
            with self.subTest(said=said[:40]):
                self.assertIn(said, entry)

    def test_the_folders_entry_says_it_is_one_level_and_why(self):
        with open(os.path.join(helpers.REPO, "CHANGELOG.md"), encoding="utf-8") as f:
            entry = changelog("0.1.29") if "## 0.1.29 " in f.read() else ""
        name = heavyset.folder("2026-12-21", 1).removeprefix("/")
        self.assertIn(f"comes in as one folder at the top of Routines, {name} for example", entry)
        self.assertIn("HeavySet never joins two folders of the same name", entry)
        self.assertIn("its demo shows today's window, with Ask your agent and Export to workout app.", entry)


class NamesTest(unittest.TestCase):
    def test_the_readme_and_the_changelog_say_plain_names_and_how_to_join_two(self):
        for name, text in (("README", flat(readme())), ("changelog", changelog("0.1.26"))):
            with self.subTest(text=name):
                self.assertIn(NAMES, text)
                self.assertIn(MERGE, text)

    def test_the_names_they_give_are_the_tables(self):
        with open(os.path.join(helpers.REPO, "data", "heavyset.json"), encoding="utf-8") as f:
            names = [row["name"] for row in json.load(f)["exercises"].values()]
        for said in re.search(r"such as (.+?) and (.+?)\.", NAMES).groups():
            with self.subTest(name=said):
                self.assertIn(said, names)


if __name__ == "__main__":
    unittest.main()
