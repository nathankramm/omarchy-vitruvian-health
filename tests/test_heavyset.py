"""Copy for HeavySet (round 80): the shown plan's training days as HeavySet routines, by the rules HeavySet's developer
gave in writing on 2026-12-21 and its help page's syntax ("## Name", "/Folder/Path", then "A. Overhead Press, 3 sets,
8-12 reps, 3:30 rest"). A guard reads every catalog lift and every sample plan back with this file's own reader: no
comma in a name, a group letter on every exercise line, no Markdown, no "---" line, no "3x8", rest only as m:ss, no
keyword a name could be read as, the folder's line before each routine's first exercise and nothing after it a strict
reader would drop. Round 80h: timed work goes too, as sets and seconds, never reps; what a routine can't hold is named.
Round 80d: a routine's name is 32 characters at most, cut on a whole word. Every value is synthetic."""

import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

import helpers
from test_liftosaur import DAY, sample_home
from vitruvian import cli, profile, verbs_liftosaur

try:
    from vitruvian import heavyset
except ImportError:
    heavyset = None

# HeavySet reads these as a parameter wherever they stand in a part that holds a number (its developer: "2 warm-up
# sets" set 2 sets and a 2RM, from the "rm" in "warm")
KEYWORDS = ("set", "reps", "rm", "int", "intensity", "rpe", "tempo", "rest", "sec", "min")
LINE = re.compile(
    r"(?P<label>[A-Z])\. (?P<name>[^,]+), (?P<sets>\d+) sets, (?P<reps>\d+(?:-\d+)?) reps"
    r"(?:, (?P<rpe>\d+) RPE)?, (?P<rest>\d+:[0-5]\d) rest"
)
# a hold, a carry or cardio: its sets and seconds, and its rest unless it is steady cardio's one set (round 80h)
TIMED = re.compile(
    r"(?P<label>[A-Z])\. (?P<name>[^,]+), (?P<sets>\d+) sets?, (?P<seconds>\d+) seconds"
    r"(?:, (?P<rest>\d+:[0-5]\d) rest)?"
)
# round 80g: one level, never a folder inside a folder: HeavySet would add the outer one again with every plan
PATH = re.compile(r"/[A-Za-z0-9' -]+")
NAME = re.compile(r"[A-Za-z][A-Za-z' -]*")
TOOL = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
SAMPLES = ("", "--near", "--cut", "--audit", "--overflow", "--review", "--estimate", "--days", "--cut --days")
# round 80d: the most characters of a routine's name, and the words a cut one never ends on
MOST = 32
JOINING = ("and", "or", "the", "a", "an", "of", "with", "to", "for", "in", "on", "then", "first")
# each catalog lift's name for HeavySet, from the one table that holds them: a name changed there changes no test
with open(os.path.join(helpers.REPO, "data", "heavyset.json"), encoding="utf-8") as f:
    TABLE = f.read()
NAMES = {ex_id: row["name"] for ex_id, row in json.loads(TABLE)["exercises"].items()}
# before round 80h this part held only the words a timed exercise was left out by
NAMES |= {ex_id: row["name"] for ex_id, row in json.loads(TABLE)["timed"].items() if isinstance(row, dict)}
TIMED_IDS = sorted(k for k, e in profile.exercises().items() if e["kind"] in ("hold", "cardio"))
for ex_id in TIMED_IDS:
    NAMES.setdefault(ex_id, f"no name for {ex_id}")
# the README sample's routines, as the panel shows them and its codes carry them, a code a day
SAMPLE = "\n".join(
    (
        "## Vitruvian Day 1 Upper body",
        "/Vitruvian Plan of Nov 27 2026",
        f"A. {NAMES['barbell_bench_press']}, 4 sets, 6-8 reps, 8 RPE, 2:00 rest",
        f"B. {NAMES['db_one_arm_row']}, 4 sets, 8-10 reps, 8 RPE, 1:30 rest",
        f"C. {NAMES['db_lateral_raise']}, 3 sets, 12 reps, 8 RPE, 1:00 rest",
        f"D. {NAMES['db_curl']}, 3 sets, 10-12 reps, 8 RPE, 1:00 rest",
        "## Vitruvian Day 2 Lower body",
        "/Vitruvian Plan of Nov 27 2026",
        f"A. {NAMES['barbell_back_squat']}, 4 sets, 5-8 reps, 8 RPE, 2:30 rest",
        f"B. {NAMES['barbell_rdl']}, 3 sets, 8 reps, 8 RPE, 2:00 rest",
        f"C. {NAMES['db_split_squat']}, 3 sets, 10 reps, 8 RPE, 1:30 rest",
        f"D. {NAMES['db_calf_raise']}, 3 sets, 15 reps, 8 RPE, 1:00 rest",
        f"E. {NAMES['plank']}, 3 sets, 30 seconds, 1:00 rest",
        "## Vitruvian Day 3 Full body",
        "/Vitruvian Plan of Nov 27 2026",
        f"A. {NAMES['barbell_deadlift']}, 3 sets, 5 reps, 8 RPE, 2:30 rest",
        f"B. {NAMES['inverted_row']}, 4 sets, 8-10 reps, 8 RPE, 1:30 rest",
        f"C. {NAMES['db_floor_press']}, 3 sets, 8-10 reps, 8 RPE, 1:30 rest",
        f"D. {NAMES['dead_bug']}, 3 sets, 10 reps, 0:45 rest",
        "## Vitruvian Day 4 Rowing",
        "/Vitruvian Plan of Nov 27 2026",
        f"A. {NAMES['rower_steady']}, 1 set, 1800 seconds",
        f"B. {NAMES['rower_intervals']}, 6 sets, 60 seconds, 1:30 rest",
    )
)
SAMPLE_LEFT_OUT = (
    "Not in HeavySet: form cues, gear, each day's time, each hold's seconds in reserve and steady cardio's pace; they "
    "stay in your plan."
)
# the shipped sample's: a hold and cardio among its lifts, a day of nothing else, and still one code
SHORT = "\n".join(
    (
        "## Vitruvian Day 1 Upper body",
        "/Vitruvian Plan of Nov 27 2026",
        f"A. {NAMES['barbell_bench_press']}, 4 sets, 6-8 reps, 8 RPE, 2:00 rest",
        f"B. {NAMES['pull_up']}, 4 sets, 6-10 reps, 8 RPE, 2:00 rest",
        f"C. {NAMES['db_lateral_raise']}, 3 sets, 12 reps, 8 RPE, 1:00 rest",
        f"D. {NAMES['db_curl']}, 3 sets, 10-12 reps, 8 RPE, 1:00 rest",
        f"E. {NAMES['rower_steady']}, 1 set, 600 seconds",
        "## Vitruvian Day 2 Lower body",
        "/Vitruvian Plan of Nov 27 2026",
        f"A. {NAMES['barbell_back_squat']}, 4 sets, 5-8 reps, 8 RPE, 2:30 rest",
        f"B. {NAMES['barbell_rdl']}, 3 sets, 8 reps, 8 RPE, 2:00 rest",
        f"C. {NAMES['db_calf_raise']}, 3 sets, 15 reps, 8 RPE, 1:00 rest",
        f"D. {NAMES['dead_bug']}, 3 sets, 10 reps, 0:45 rest",
        f"E. {NAMES['plank']}, 3 sets, 30 seconds, 1:00 rest",
        "## Vitruvian Day 3 Rowing",
        "/Vitruvian Plan of Nov 27 2026",
        f"A. {NAMES['rower_steady']}, 1 set, 1800 seconds",
        f"B. {NAMES['rower_intervals']}, 6 sets, 60 seconds, 1:30 rest",
    )
)


def keyword_read(part):
    """The keywords HeavySet would find in a part that holds a number: none in a part without one."""
    if not re.search(r"\d", part):
        return []
    return [k for k in KEYWORDS if k in part.lower()]


def broken(text, folder=True):
    """Every rule the text breaks, read as a strict reader reads it: a routine is "## Name", its folder's path, then
    one exercise line or more, and nothing else. A later day's code (folder=False) has no path at all: its exercises
    follow its name."""
    out = [] if text.isascii() else ["not ASCII"]
    state = "start"
    for n, line in enumerate(text.split("\n"), 1):
        where = f"line {n} {line!r}"
        if line.strip() == "" or line.startswith("---"):
            out.append(f"{where}: a blank or --- line")
            continue
        if re.search(r"\d\s*[xX×]\s*\d", line):
            out.append(f"{where}: set notation with x")
        if re.search(r"\*\*|__|`|\[|\]|^\s*[-*+>]\s|^\s*\d+[.)]\s|^#(?!# )|^## #", line):
            out.append(f"{where}: Markdown")
        if line.startswith("## "):
            if state not in ("start", "exercise"):
                out.append(f"{where}: a routine with no exercise before it")
            if not re.fullmatch(r"## [A-Za-z0-9' -]+", line):
                out.append(f"{where}: the routine's name")
            state = "header" if folder else "path"
        elif state == "header":
            if not PATH.fullmatch(line):
                out.append(f"{where}: no folder of one level right after the routine's name")
            state = "path"
        elif state in ("path", "exercise"):
            out += [f"{where}: {p}" for p in broken_exercise(line)]
            state = "exercise"
        else:
            out.append(f"{where}: before any routine")
    if state != "exercise":
        out.append("the text ends before an exercise")
    return out


def read(line):
    """An exercise line as HeavySet reads it, a lift or a timed one, or None."""
    return LINE.fullmatch(line) or TIMED.fullmatch(line)


def broken_exercise(line):
    m = read(line)
    if m is None:
        return ["not an exercise line: a group letter, the name and only its parameters"]
    out = []
    name = m["name"]
    if not NAME.fullmatch(name) or name != name.strip() or "  " in name:
        out.append(f"the name {name!r}")
    if keyword_read(f"{m['label']}. {name}"):
        out.append(f"a keyword in the name {name!r} read as one")
    for part in line.split(", ")[1:]:
        if len(keyword_read(part)) != 1:
            out.append(f"the part {part!r} reads as {keyword_read(part)}")
        # seconds are a timed line's duration and nothing else's: "90 seconds rest" also sets one
        if re.search(r"\b(?:min|mins|minutes|sec|secs|seconds)\b", re.sub(r"^\d+ seconds$", "", part), re.I):
            out.append(f"the part {part!r} says time in words")
    return out


def fitted(day, title):
    """A routine's name by round 80d's rule, worked out again: the most whole words of its title that keep the name to
    32 characters and leave no joining word last; the whole title when it fits, whatever it ends on."""
    start = ["Vitruvian", *day.split()]
    words = [w.strip("-'") for w in re.sub(r"[^A-Za-z0-9' -]+", " ", title).split()]
    full = start + [w for w in words if w]
    ends = [
        n
        for n in range(len(start), len(full) + 1)
        if len(" ".join(full[:n])) <= MOST and (n in (len(start), len(full)) or full[n - 1].lower() not in JOINING)
    ]
    return " ".join(full[: max(ends)])


def labels(text):
    """Each routine's group letters, in order."""
    out = []
    for line in text.split("\n"):
        if line.startswith("## "):
            out.append([])
        elif read(line):
            out[-1].append(line[0])
    return out


def hold(ex_id, **over):
    return {"id": ex_id, "name": ex_id, "sets": 3, "seconds": 40, "rest_s": 60, "left_s": 10} | over


def cardio(ex_id, minutes, effort="easy", **over):
    return {"id": ex_id, "name": ex_id, "minutes": minutes, "effort": effort} | over


def clock(seconds):
    """Rest as a person's watch shows it, worked out again."""
    whole, left = divmod(seconds, 60)
    return f"{whole}:{str(left).zfill(2)}"


def dose_of(ex, kind):
    """What HeavySet should read for an exercise of the plan, from the plan's own numbers: a lift's sets, reps and rest;
    a timed one's sets, seconds and rest, intervals a set for each whole round that fits, steady cardio one set."""
    if kind == "lift":
        reps = "-".join(str(r) for r in ex["reps"]) if isinstance(ex["reps"], list) else str(ex["reps"])
        return {"sets": ex["sets"], "reps": reps, "rest": clock(ex["rest_s"])}
    if kind == "hold":
        return {"sets": ex["sets"], "seconds": ex["seconds"], "rest": clock(ex["rest_s"])}
    if ex["effort"] != "intervals":
        return {"sets": 1, "seconds": 60 * ex["minutes"], "rest": None}
    a_round = ex["hard_s"] + ex["easy_s"]
    rounds = next(n for n in range(60 * ex["minutes"] // a_round, -1, -1) if n * a_round <= 60 * ex["minutes"])
    return {"sets": rounds or 1, "seconds": ex["hard_s"], "rest": clock(ex["easy_s"])}


def read_dose(line):
    """The same from a line of the text; None for a line HeavySet can't read."""
    m = read(line)
    if m is None:
        return None
    got = m.groupdict()
    what = {"reps": got["reps"]} if "reps" in got else {"seconds": int(got["seconds"])}
    return {"sets": int(got["sets"]), **what, "rest": got["rest"]}


def kinds_of(p):
    """Each exercise of the plan in its order, with its kind."""
    catalog = profile.exercises()
    return [(e, (catalog.get(e["id"]) or e)["kind"]) for s in p["sessions"] for e in s["exercises"]]


def exercise_lines(text):
    return [line for line in text.split("\n") if not line.startswith(("## ", "/"))]


def left_out(p, painted):
    try:
        return heavyset.left_out(p, painted)
    except TypeError:  # before round 80h, which named the timed work too
        return None


def lift(ex_id, **over):
    ex = {"id": ex_id, "name": ex_id, "sets": 3, "reps": [8, 12], "rest_s": 90, "rir": 2}
    ex.update(over)
    return ex


def plan_of(days):
    """A plan and the tab's painting of it, from [(title, [exercise, ...])]."""
    p = {"start_date": "2026-12-21", "sessions": []}
    painted = {"sessions": []}
    for n, (title, exs) in enumerate(days, 1):
        p["sessions"].append({"name": title, "exercises": exs})
        rows = [{"cue": "", "workaround": "", "gear_shown": ""} for _ in exs]
        painted["sessions"].append({"day": f"Day {n}", "title": title, "minutes": "", "exercises": rows})
    return p, painted


def shown_plan(home, today):
    """The plan the Plan tab shows, and its painting, read in this process as the verbs read it."""
    return verbs_liftosaur.shown(cli.Ctx(helpers.engine_env(home, today), "", "us"))


class HeavySetTest(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(heavyset, "no HeavySet export")


class TableTest(HeavySetTest):
    def test_every_catalog_lift_has_exactly_one_entry_a_name_and_its_source(self):
        """Round 80b: the table is the one place a name is changed, so no lift is in it twice, which json.loads would
        take the last of without a word."""
        catalog = profile.exercises()
        twice = []

        def once(pairs):
            keys = [k for k, _ in pairs]
            twice.extend(k for k in set(keys) if keys.count(k) > 1)
            return dict(pairs)

        t = json.loads(TABLE, object_pairs_hook=once)
        self.assertEqual(twice, [])
        self.assertEqual(set(t["exercises"]), {k for k, e in catalog.items() if e["kind"] == "lift"})
        self.assertEqual(set(t["timed"]), set(TIMED_IDS))
        for ex_id, row in [*t["exercises"].items(), *t["timed"].items()]:
            with self.subTest(exercise=ex_id):
                self.assertIsInstance(row, dict)
                self.assertEqual(set(row), {"name", "source"})
                self.assertTrue(row["name"].strip())
                self.assertIn(row["source"], t["sources"])

    def test_every_catalog_exercise_is_a_lift_a_hold_or_cardio(self):
        """Round 80i: routines() sends whatever isn't a lift as timed work, while TIMED_IDS counts holds and cardio
        alone, so an exercise of a fourth kind would go with no name and no test would say so."""
        kinds = {k: e.get("kind") for k, e in profile.exercises().items()}
        self.assertEqual({k: kind for k, kind in kinds.items() if kind not in ("lift", "hold", "cardio")}, {})

    def test_no_two_exercises_share_a_name(self):
        """Round 80h: Timed Exercise is a switch of the exercise, so a lift of a timed one's name would lose its
        reps."""
        names = [name.lower() for name in NAMES.values()]
        self.assertEqual({n for n in names if names.count(n) > 1}, set())

    def test_one_file_reads_the_table(self):
        folder = os.path.join(helpers.REPO, "python", "vitruvian")
        readers = []
        for name in sorted(n for n in os.listdir(folder) if n.endswith(".py")):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                if "heavyset.json" in f.read():
                    readers.append(name)
        self.assertEqual(readers, ["heavyset.py"])

    def test_every_name_is_read_whole_by_every_version(self):
        for ex_id, name in NAMES.items():
            with self.subTest(exercise=ex_id):
                self.assertRegex(name, rf"^{NAME.pattern}$")
                self.assertEqual(keyword_read(name), [])
                self.assertEqual(name, name.strip())

    def test_no_word_of_it_claims_heavysets_own_name(self):
        """Round 80c: HeavySet has no fixed list of names, so nothing can be confirmed as its own, now or later."""
        t = json.loads(TABLE)
        for key, said in [("about", t["about"]), *t["sources"].items()]:
            with self.subTest(text=key):
                self.assertNotRegex(f"{key} {said}", r"(?i)confirm|built[- ]?in\b|\byet\b")

    def test_its_note_says_what_heavyset_does_with_names(self):
        about = json.loads(TABLE)["about"]
        for said in (
            "This table is the one place a name is changed.",
            "HeavySet has no fixed list of exercise names",
            "its search suggests up to five names that vary",
            "Vitruvian sends each lift's plain name, and each timed exercise's",
            "its Timed Exercise switch in HeavySet is turned on once",
        ):
            with self.subTest(said=said):
                self.assertIn(said, about)

    def test_each_source_is_vitruvians_plain_name_or_a_dated_list_from_its_developer(self):
        """None has come. Should one, its names go in the table with that source, and nowhere else."""
        listed = r"HeavySet's developer's list of \d{4}-\d{2}-\d{2}"
        t = json.loads(TABLE)
        for key, said in t["sources"].items():
            with self.subTest(source=key):
                self.assertRegex(said, rf"^(?:Vitruvian's plain name for the (?:lift|timed exercise)|{listed})")
        bench = t["sources"][t["exercises"]["barbell_bench_press"]["source"]]
        self.assertRegex(bench, rf"(?:; it imported as a new exercise on a real iPhone on 2026-12-21$|^{listed})")

    def test_the_timed_names_the_iphone_took_say_so(self):
        """Round 80h, item 150: three lines pasted on 2026-12-27."""
        t = json.loads(TABLE)
        rows = {k: row for k, row in t["timed"].items() if isinstance(row, dict)}
        seen = {k for k, row in rows.items() if "2026-12-27" in t["sources"][row["source"]]}
        self.assertEqual(seen, {"db_farmer_carry", "kb_carry", "rower_intervals"})


class LibraryTest(HeavySetTest):
    """Every lift in the catalog, a day of twelve at a time, at every end of every dose a plan may hold."""

    def test_every_lift_passes_every_rule(self):
        catalog = profile.exercises()
        t = heavyset.table()
        ids = sorted(k for k, e in catalog.items() if e["kind"] == "lift")
        doses = [
            {"sets": 1, "reps": 1, "rest_s": 0, "rir": 0},
            {"sets": 10, "reps": [6, 50], "rest_s": 600, "rir": 5},
            {"sets": 3, "reps": [8, 12], "rest_s": 45, "rir": 3},
            {"sets": 4, "reps": 10, "rest_s": 90, "rir": 1},
        ]
        for dose in doses:
            days = [(f"Day {i // 12 + 1}", [lift(x, **dose) for x in ids[i : i + 12]]) for i in range(0, len(ids), 12)]
            p, painted = plan_of(days)
            text = heavyset.text(heavyset.routines(p, painted, catalog), heavyset.folder("2026-12-21"))
            with self.subTest(dose=dose):
                self.assertEqual(broken(text), [])
                names = [read(line)["name"] for line in exercise_lines(text) if read(line)]
                self.assertEqual(names, [t["exercises"][x]["name"] for x in ids])
                self.assertEqual(labels(text), [list("ABCDEFGHIJKL"[: len(d[1])]) for d in days])

    def test_rest_is_always_minutes_and_seconds(self):
        cases = ((0, "0:00 rest"), (45, "0:45 rest"), (90, "1:30 rest"), (180, "3:00 rest"), (600, "10:00 rest"))
        for seconds, said in cases:
            with self.subTest(seconds=seconds):
                self.assertEqual(heavyset.rest(seconds), said)

    def test_sets_reps_and_rpe_as_the_help_page_writes_them(self):
        line = heavyset.exercise_line("A", "Overhead Press", lift("x", sets=3, reps=[8, 12], rest_s=210, rir=2))
        self.assertEqual(line, "A. Overhead Press, 3 sets, 8-12 reps, 8 RPE, 3:30 rest")
        line = heavyset.exercise_line("B", "Dead Bug", lift("x", sets=3, reps=10, rest_s=45, rir=2), no_rir=True)
        self.assertEqual(line, "B. Dead Bug, 3 sets, 10 reps, 0:45 rest")
        for rir in range(6):
            with self.subTest(rir=rir):
                self.assertIn(f", {10 - rir} RPE, ", heavyset.exercise_line("A", "Squat", lift("x", rir=rir)))


class OwnNamesTest(HeavySetTest):
    """A lift of the plan's own ("other") goes by its words, made safe for every version."""

    NASTY = (
        ("Press, close grip", "Press close grip"),
        ("2 warm-up sets of curls", "warm-up sets of curls"),
        ("**Bold** row #1", "Bold row"),
        ("- Bulleted press", "Bulleted press"),
        ("Pull/push 3x8", "Pull push x"),
        ("Café squat: 90 sec", "Cafe squat sec"),
        ("Push---pull", "Push-pull"),
        ("---", ""),
        ("Сквот", ""),
    )

    def test_a_name_loses_what_would_split_or_be_read(self):
        for raw, said in self.NASTY:
            with self.subTest(raw=raw):
                self.assertEqual(heavyset.safe_name(raw), said)

    def test_each_passes_every_rule(self):
        exs = [{"kind": "lift", **lift("other", name=raw)} for raw, _ in self.NASTY]
        p, painted = plan_of([("Day 1", exs)])
        text = heavyset.text(heavyset.routines(p, painted, profile.exercises()), heavyset.folder("2026-12-21"))
        self.assertEqual(broken(text), [])
        self.assertIn("A. Press close grip, 3 sets", text)
        self.assertIn("H. Exercise, 3 sets", text)

    def test_a_title_keeps_its_words_and_numbers_and_nothing_else(self):
        p, painted = plan_of([("Legs, core: 1/2 (up)", [lift("barbell_back_squat")])])
        rows = heavyset.routines(p, painted, profile.exercises())
        self.assertEqual(rows[0]["name"], "Vitruvian Day 1 Legs core 1 2 up")
        self.assertEqual(broken(heavyset.text(rows, heavyset.folder("2026-12-21"))), [])


class RoutineNameTest(HeavySetTest):
    """Round 80d: HeavySet wraps a long routine name in its list and cuts it off on the routine's page (the owner's
    iPhone, 2026-12-23), so a name is 32 characters at most, cut on a whole word."""

    CUT = (
        # the audit sample's, as its iPhone import showed them, and as they are now
        (
            "Day 1",
            "Upper body push and pull, the shoulders and chest first, then the arms",
            "Vitruvian Day 1 Upper body push",
        ),
        # 32 to the letter
        ("Day 2", "Lower body squat and hip work with the knee in range", "Vitruvian Day 2 Lower body squat"),
        # no joining word last, two in a row, or with a capital
        ("Day 5", "Lower body: the deadlift first, then the legs", "Vitruvian Day 5 Lower body"),
        ("Day 3", "Push, then the pull-ups and dips", "Vitruvian Day 3 Push"),
        ("Day 1", "Core and The long carry outside", "Vitruvian Day 1 Core"),
        # a joining word inside stays; the comma after the last word goes
        ("Day 4", "Press and row, heavy all day", "Vitruvian Day 4 Press and row"),
        # a word too long to fit is never cut inside: the day alone
        ("Day 6", "Posterior-chain-and-hamstring strength", "Vitruvian Day 6"),
        # a day of the week leaves less room; one letter too many is a word too many
        ("Monday", "Upper body heavy presses", "Vitruvian Monday Upper body"),
        ("Wednesday", "Lower body with an easy ride home", "Vitruvian Wednesday Lower body"),
    )
    WHOLE = (
        ("Day 1", "Upper body", "Vitruvian Day 1 Upper body"),
        ("Day 2", "Lower body squat", "Vitruvian Day 2 Lower body squat"),
        ("Day 3", "Squat first", "Vitruvian Day 3 Squat first"),
        ("Day 4", "Lower body first", "Vitruvian Day 4 Lower body first"),
        ("Thursday", "Upper body", "Vitruvian Thursday Upper body"),
        ("Day 5", "", "Vitruvian Day 5"),
    )

    def name(self, day, title):
        p, painted = plan_of([(title, [lift("barbell_back_squat")])])
        painted["sessions"][0]["day"] = day
        rows = heavyset.routines(p, painted, profile.exercises())
        self.assertEqual(broken(heavyset.text(rows, heavyset.folder("2026-12-21"))), [])
        return rows[0]["name"]

    def test_a_long_title_is_cut_on_a_whole_word(self):
        for day, title, name in self.CUT:
            with self.subTest(title=title):
                self.assertEqual((self.name(day, title), fitted(day, title)), (name, name))

    def test_a_title_that_fits_is_kept_whole_whatever_it_ends_on(self):
        for day, title, name in self.WHOLE:
            with self.subTest(title=title):
                self.assertEqual((self.name(day, title), fitted(day, title)), (name, name))

    def test_a_cut_name_ends_on_no_joining_word(self):
        for word in JOINING:
            with self.subTest(word=word):
                self.assertEqual(self.name("Day 1", f"Squat {word} deadlifts all morning"), "Vitruvian Day 1 Squat")


class TimedTest(HeavySetTest):
    """Round 80h: holds, carries and cardio are sets and seconds, HeavySet's Duration. The owner's iPhone took such
    lines on 2026-12-27: the sets and rest at once, the seconds once the exercise's own Timed Exercise is on."""

    def routine(self, *exercises):
        p, painted = plan_of([("Day", list(exercises))])
        rows = heavyset.routines(p, painted, profile.exercises())
        text = heavyset.text(rows, heavyset.folder("2026-12-21"))
        self.assertEqual(broken(text), [])
        return rows[0]

    def lines(self, *exercises):
        return self.routine(*exercises)["lines"]

    def test_the_lines_the_iphone_took(self):
        got = self.lines(
            cardio("rower_intervals", 12, "intervals", hard_s=40, easy_s=80),
            hold("db_farmer_carry", rest_s=60),
            hold("kb_carry", rest_s=45),
        )
        self.assertEqual(
            got,
            [
                "A. Rowing Intervals, 6 sets, 40 seconds, 1:20 rest",
                "B. Dumbbell Farmer Carry, 3 sets, 40 seconds, 1:00 rest",
                "C. Kettlebell Carry, 3 sets, 40 seconds, 0:45 rest",
            ],
        )

    def test_steady_cardio_is_one_set_of_all_its_time(self):
        for minutes, effort, seconds in ((30, "easy", 1800), (1, "moderate", 60), (120, "easy", 7200)):
            with self.subTest(minutes=minutes):
                self.assertEqual(
                    self.lines(cardio("rower_steady", minutes, effort)), [f"A. Rowing, 1 set, {seconds} seconds"]
                )

    def test_intervals_are_the_whole_rounds_that_fit(self):
        for minutes, hard, easy, said in (
            (15, 60, 90, "6 sets, 60 seconds, 1:30 rest"),
            (10, 60, 90, "4 sets, 60 seconds, 1:30 rest"),
            (15, 40, 80, "7 sets, 40 seconds, 1:20 rest"),
            (1, 600, 900, "1 set, 600 seconds, 15:00 rest"),
        ):
            with self.subTest(minutes=minutes, hard=hard):
                got = self.lines(cardio("bike_intervals", minutes, "intervals", hard_s=hard, easy_s=easy))
                self.assertEqual(got, [f"A. Bike Intervals, {said}"])

    def test_a_hold_of_one_set_and_no_rest(self):
        self.assertEqual(self.lines(hold("wall_sit", sets=1, rest_s=0)), ["A. Wall Sit, 1 set, 40 seconds, 0:00 rest"])

    def test_a_move_on_each_side_is_one_line_that_says_so(self):
        for ex_id, name, said in (
            ("side_plank", "Side plank, each side", "Side Plank Each Side"),
            ("side_plank", "Side plank", "Side Plank"),
            ("db_suitcase_carry", "Suitcase carry, slow, per side", "Dumbbell Suitcase Carry Per Side"),
            ("kb_carry", "Kettlebell carry (each arm)", "Kettlebell Carry Each Arm"),
            # a bell in each hand is how it is held: both hands at once, no second go
            ("db_farmer_carry", "Dumbbell farmer carry, one in each hand", "Dumbbell Farmer Carry"),
            ("sandbag_carry", "Sandbag carry, on each arm in turn", "Sandbag Carry"),
        ):
            with self.subTest(name=name):
                self.assertEqual(self.lines(hold(ex_id, name=name)), [f"A. {said}, 3 sets, 40 seconds, 1:00 rest"])

    def test_every_exercise_goes_in_the_plans_order(self):
        got = self.lines(
            cardio("jump_rope_steady", 3),
            lift("barbell_bench_press"),
            hold("plank"),
            lift("dead_bug", reps=10),
            cardio("rower_steady", 5),
        )
        self.assertEqual(
            [line.split(",")[0] for line in got],
            ["A. Jump Rope", "B. Bench Press", "C. Plank", "D. Dead Bug", "E. Rowing"],
        )

    def test_every_timed_exercise_passes_every_rule_at_every_end(self):
        """Every hold and cardio of the catalog, a day of twelve at a time, read back to the plan's own numbers."""
        catalog = profile.exercises()
        doses = [
            ({"sets": 1, "seconds": 5, "rest_s": 0, "left_s": 1}, {"minutes": 1, "effort": "easy"}),
            ({"sets": 10, "seconds": 300, "rest_s": 600, "left_s": 9}, {"minutes": 120, "effort": "moderate"}),
            (
                {"sets": 3, "seconds": 45, "rest_s": 75, "left_s": 5},
                {"minutes": 120, "effort": "intervals", "hard_s": 5, "easy_s": 5},
            ),
            (
                {"sets": 2, "seconds": 30, "rest_s": 61, "left_s": 5},
                {"minutes": 20, "effort": "intervals", "hard_s": 600, "easy_s": 900},
            ),
        ]
        for held, moved in doses:
            exs = [{"id": x, "name": x, **(held if catalog[x]["kind"] == "hold" else moved)} for x in TIMED_IDS]
            p, painted = plan_of([(f"Day {n}", exs[n : n + 12]) for n in range(0, len(exs), 12)])
            text = heavyset.text(heavyset.routines(p, painted, catalog), heavyset.folder("2026-12-21"))
            with self.subTest(dose=moved):
                self.assertEqual(broken(text), [])
                lines = exercise_lines(text)
                self.assertEqual([read(x)["name"] for x in lines if read(x)], [NAMES[x] for x in TIMED_IDS])
                self.assertEqual([read_dose(x) for x in lines], [dose_of(e, k) for e, k in kinds_of(p)])

    def test_one_of_the_plans_own_goes_by_its_words(self):
        for kind, ex in (("hold", hold("other")), ("cardio", cardio("other", 10))):
            with self.subTest(kind=kind):
                got = self.lines(ex | {"kind": kind, "name": "Bear crawl, 2 laps: slow"})
                self.assertEqual([line.split(", ")[0] for line in got], ["A. Bear crawl laps slow"])

    def test_the_names_to_turn_on_are_the_timed_ones(self):
        got = self.routine(hold("plank"), lift("barbell_bench_press"), cardio("rower_steady", 5))
        self.assertEqual(got.get("timed"), ["Plank", "Rowing"])


class LeftOutTest(HeavySetTest):
    """What a routine truly can't hold, named, and nothing that went."""

    def test_what_stays_is_named(self):
        p, painted = plan_of(
            [
                ("Upper", [lift("barbell_bench_press", load="the 50 lb dumbbells"), hold("plank")]),
                ("Outside", [cardio("outdoor_walk", 30)]),
            ]
        )
        first, last = painted["sessions"][0], painted["sessions"][1]
        first["minutes"], first["exercises"][0]["cue"] = "about 40 min", "elbows tucked"
        first["exercises"][1]["gear_shown"] = "mat"
        last["exercises"][0]["bad_weather"] = "the same time on the rower"
        self.assertEqual(
            left_out(p, painted),
            "Not in HeavySet: form cues, gear, weights, each day's time, each hold's seconds in reserve, steady "
            "cardio's pace and the bad-weather swaps; they stay in your plan.",
        )

    def test_each_alone(self):
        for ex, said in (
            (hold("plank"), "each hold's seconds in reserve"),
            (cardio("rower_steady", 30, "moderate"), "steady cardio's pace"),
            (lift("barbell_bench_press", load="the 50 lb dumbbells"), "weights"),
        ):
            with self.subTest(said=said):
                p, painted = plan_of([("Upper", [ex])])
                self.assertEqual(left_out(p, painted), f"Not in HeavySet: {said}; they stay in your plan.")

    def test_a_workaround_alone_is_a_form_cue(self):
        p, painted = plan_of([("Upper", [lift("barbell_bench_press")])])
        painted["sessions"][0]["exercises"][0]["workaround"] = "elbows tucked: spares the shoulder"
        self.assertEqual(left_out(p, painted), "Not in HeavySet: form cues; they stay in your plan.")

    def test_nothing_left_out_says_nothing(self):
        """Intervals go whole: their hard piece, their easy piece and their rounds."""
        p, painted = plan_of(
            [
                ("Upper", [lift("barbell_bench_press")]),
                ("Rowing", [cardio("rower_intervals", 15, "intervals", hard_s=60, easy_s=90)]),
            ]
        )
        self.assertEqual(left_out(p, painted), "")


class FolderTest(HeavySetTest):
    def test_each_plan_has_a_folder_of_its_own(self):
        self.assertEqual(heavyset.folder("2026-12-21"), "/Vitruvian Plan of Dec 21 2026")
        self.assertEqual(heavyset.folder("2026-12-21", 2), "/Vitruvian Plan 2 of Dec 21 2026")
        self.assertEqual(heavyset.folder("2026-01-05", 1), "/Vitruvian Plan of Jan 5 2026")

    def test_it_is_never_inside_another(self):
        """Round 80g: HeavySet puts a code's folder inside the one picked and never joins two of a name (the owner's
        iPhone, 2026-12-23), so a folder for every plan came in again with each."""
        for nth in (1, 2, 11):
            with self.subTest(nth=nth):
                self.assertEqual(heavyset.folder("2026-12-21", nth).count("/"), 1)

    def test_the_folder_comes_before_each_routines_first_exercise(self):
        p, painted = plan_of([("A", [lift("barbell_bench_press")]), ("B", [lift("barbell_back_squat")])])
        path = "/Vitruvian Plan of Dec 21 2026"
        text = heavyset.text(heavyset.routines(p, painted, profile.exercises()), path)
        self.assertEqual(
            text.split("\n"),
            [
                "## Vitruvian Day 1 A",
                path,
                f"A. {NAMES['barbell_bench_press']}, 3 sets, 8-12 reps, 8 RPE, 1:30 rest",
                "## Vitruvian Day 2 B",
                path,
                f"A. {NAMES['barbell_back_squat']}, 3 sets, 8-12 reps, 8 RPE, 1:30 rest",
            ],
        )


class SamplePlansTest(HeavySetTest):
    """Every sample plan, read as the Plan tab shows it, through the function."""

    @classmethod
    def setUpClass(cls):
        cls.homes = {}
        today = dt.date.today().isoformat()
        for flag in SAMPLES:
            out = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "sample")
            subprocess.run([sys.executable, "-B", TOOL, out, *flag.split()], check=True, capture_output=True)
            cls.homes[flag or "default"] = (out, today)
        cls.homes["readme"] = (sample_home(), DAY)

    def test_every_sample_plan_passes_every_rule(self):
        catalog = profile.exercises()
        for name, (home, today) in self.homes.items():
            with self.subTest(sample=name):
                found = shown_plan(home, today)
                self.assertIsNotNone(found)
                p, painted = found
                text = heavyset.text(heavyset.routines(p, painted, catalog), heavyset.folder(p["start_date"]))
                self.assertEqual(broken(text), [])
                # every exercise of every day, in its order, with the plan's own numbers (round 80h)
                self.assertEqual([read_dose(x) for x in exercise_lines(text)], [dose_of(e, k) for e, k in kinds_of(p)])

    def test_every_sample_plans_routines_have_short_names(self):
        catalog = profile.exercises()
        names = {}
        for name, (home, today) in self.homes.items():
            p, painted = shown_plan(home, today)
            rows = heavyset.routines(p, painted, catalog)
            names[name] = [r["name"] for r in rows]
            for r, s in zip(rows, painted["sessions"], strict=True):
                with self.subTest(sample=name, day=r["day"]):
                    self.assertLessEqual(len(r["name"]), MOST)
                    self.assertEqual(r["name"], fitted(s["day"], s["title"]))
        self.assertEqual(
            names["--audit"],
            [
                "Vitruvian Day 1 Upper body push",
                "Vitruvian Day 2 Lower body squat",
                "Vitruvian Day 3 Conditioning",
                "Vitruvian Day 4 Upper body pull",
                "Vitruvian Day 5 Lower body",
                "Vitruvian Day 6 A long easy",
            ],
        )
        self.assertEqual(names["--days"][0], "Vitruvian Monday Upper body")

    def test_the_readme_samples_routines(self):
        home, today = self.homes["readme"]
        p, painted = shown_plan(home, today)
        rows = heavyset.routines(p, painted, profile.exercises())
        self.assertEqual(heavyset.text(rows, heavyset.folder(p["start_date"])), SAMPLE)
        self.assertEqual(left_out(p, painted), SAMPLE_LEFT_OUT)


if __name__ == "__main__":
    unittest.main()
