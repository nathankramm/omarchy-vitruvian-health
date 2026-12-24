"""Round 80b: what the README and the changelog say of HeavySet is what the owner's iPhone showed on 2026-12-21. The
shortcut's link is the engine's own, its four actions in the order that works, the paste button is the person's tap, and
nothing in the repo says HeavySet takes the routines by itself. Round 80c: HeavySet has no fixed list of exercise names,
so nothing promises a match. Round 80d: where to paste, a later day's code too, and the check of it on 2026-12-23."""

import json
import os
import re
import unittest

import helpers
from test_hae_readme import flat, readme, section
from test_heavyset import MOST, SAMPLE
from test_heavyset_verbs import SHORTCUT

ACTIONS = "Scan QR or Barcode, Get Text from Input, Copy to Clipboard, Open App (HeavySet)"
ALLOW = "set Settings › Apps › HeavySet › Paste from Other Apps to Allow"
FOLDER = (
    "HeavySet adds the plan's folder from wherever you paste, so paste from the top of Routines, and for later days "
    "open the plan's folder on the folder screen."
)
NEXT_DAYS = (
    "for each next day, › shows its code; paste it the same way, but on the folder screen open the plan's folder "
    "(Vitruvian › Plan of Dec 21 2026), then "
)
NAMES = (
    "HeavySet has no fixed list of exercise names, so Vitruvian sends plain names such as Bench Press and Leg Press."
)
MERGE = (
    "If your HeavySet already has a lift under another name, the import adds it as a new exercise: open either one and "
    "use Merge & Replace Exercise to join them."
)
# round 80's claim, in two halves so this file isn't one of its holders: HeavySet asking by itself, or a button named
# Import to tap first. Words split over a comment's or a quote's lines count
CLAIMS = (r"offers?[\s#>]+to[\s#>]+" + "install", r"tap[\s#>]+\**" + r"Import\b")
# round 80b's promise of a match, in halves likewise. The decisions and the ledger keep it as what was said then
PROMISES = (r"built-in[\s#>]+" + r"list\b", r"none[\s#>]+(?:is|confirmed)[\s#>]+" + r"yet\b")
RECORDS = (os.path.join("docs", "decisions.md"), os.path.join("docs", "findings-ledger.md"))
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


class ReadmeTest(unittest.TestCase):
    def setUp(self):
        text = readme()
        start = text.find("**HeavySet** is a lifting app for iPhone.")
        self.heavyset = flat(text[start : text.index("The ideal is a lifelong goal", start)])
        self.leaves = flat(section(text, "What leaves your computer"))

    def test_the_route_is_the_shortcut_then_the_paste_button(self):
        self.assertIn(f"[Send to HeavySet]({SHORTCUT})", self.heavyset)
        self.assertIn("**First time? Add the shortcut ›**", self.heavyset)
        self.assertIn(
            "run Send to HeavySet and point it at the plan's code. HeavySet opens: at the top of Routines, tap the "
            "paste button, then **Import** and **Choose**.",
            self.heavyset,
        )
        self.assertIn(
            f"A plan too long for one code gets a code a day, with ‹ and › between them: {NEXT_DAYS}", self.heavyset
        )
        self.assertIn(f"{NEXT_DAYS}**Choose**. {FOLDER}", self.heavyset)
        self.assertIn("open HeavySet and, at the top of Routines, tap paste.", self.heavyset)
        self.assertIn(f"four actions in this order: {ACTIONS}.", self.heavyset)
        self.assertIn(ALLOW, self.heavyset)
        self.assertIn("Importing needs HeavySet's upgrade", self.heavyset)

    def test_what_was_checked_on_a_real_iphone(self):
        self.assertIn(
            "Checked on a real iPhone on 2026-12-21, HeavySet upgraded: the sample plan pictured above came in as the "
            "folder Vitruvian › Plan of Dec 21 2026 with its three routines in order, every exercise with the right "
            "sets and reps; Bench Press, opened, had 4 sets, 6–8 reps, 2:00 rest and RPE 8.",
            self.heavyset,
        )
        self.assertIn(
            "A code a day was checked on 2026-12-23: Day 2's routine, pasted with the plan's folder opened on the "
            "folder screen, landed beside Day 1's in Vitruvian › Plan of Dec 23 2026.",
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
            "Checked on a real iPhone: the sample plan came in as the folder Vitruvian › Plan of Dec 21", entry
        )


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
