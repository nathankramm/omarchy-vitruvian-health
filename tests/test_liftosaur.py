"""Copy for Liftosaur (round 76): the shown plan's training days as Liftosaur's program, format v3 as round 51L's phone
check settled it. A lift is "Name, Equipment / 4x6-8 120s / warmup: none", with no load and no RPE (an RPE makes
Liftosaur choose a weight); a hold is timed ("3x1 30s|60s"), and so is cardio; each note gives the effort, then the
plan's own cue and workaround, then only the gear Liftosaur's line doesn't say. The link is Liftosaur's v2 export,
read back here by the tests' own decoder; nothing of the record but the days reaches it. Every value is synthetic."""

import base64
import gzip
import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.parse

import helpers
import qr_oracle
from test_coach import HOME_GYM, cardio, check, coach_home, exercise, read, save_profile, valid_plan
from test_weekdays import MON_THU, saved_home
from vitruvian import liftosaur, profile, verbs_liftosaur

TOOL = os.path.join(helpers.REPO, "tools", "readme_fixture.py")
DAY = "2026-11-27"
FAKE_COPY = os.path.join(helpers.FIXTURES, "fake-wl-copy")
PREFIX = "data:application/octet-stream;base64,"
# the README sample's program, as the window shows it
SAMPLE = "\n".join(
    (
        "// - Lifts: All sets at top reps: add 5 lb or the next dumbbell; at 50 lb, add a rep, then slow the "
        "lowering to 3 s. Any set or hold short: repeat it; short twice in a row: go back one step.",
        "// - Bodyweight: Top reps on every set with reps to spare: add 1 rep a set.",
        "// - Holds: Every hold ends with more than 10 s left: add 5 s.",
        "// - Cardio: A row stays at full sentences: add 2 min, up to the session's 60 min. The intervals "
        "feel steady: add 1 round.",
        "// - Habit: Spend the 5-minute warm-up on easy rowing and band pull-aparts.",
        "// - Habit: Do the days in order. If you miss one, do it at your next chance and keep going.",
        "# Week 1",
        "// About 35 of your 60 min, warm-up included.",
        "## Upper body",
        "// 2 reps in reserve · elbows tucked, bar to the lower chest: spares the left shoulder · rack",
        "Bench Press, Barbell / 4x6-8 120s / warmup: none",
        "// 2 reps in reserve · elbow close to your side: spares the left shoulder",
        "Bent Over One Arm Row, Dumbbell / 4x8-10 90s / warmup: none",
        "// 2 reps in reserve · raise only to shoulder height",
        "Lateral Raise, Dumbbell / 3x12 60s / warmup: none",
        "// 2 reps in reserve · elbows still at your sides; lower the weight slowly",
        "Bicep Curl, Dumbbell / 3x10-12 60s / warmup: none",
        "",
        "",
        "// About 42 of your 60 min, warm-up included.",
        "## Lower body",
        "// 2 reps in reserve · brace, then sit down between your heels, chest up · rack",
        "Squat, Barbell / 4x5-8 150s / warmup: none",
        "// 2 reps in reserve · hips back, bar close to your legs, back flat · rack",
        "Romanian Deadlift, Barbell / 3x8 120s / warmup: none",
        "// 2 reps in reserve · torso tall, front heel down, lower straight down",
        "Split Squat, Dumbbell / 3x10 90s / warmup: none",
        "// 2 reps in reserve · pause at the top, then lower slowly",
        "Standing Calf Raise, Dumbbell / 3x15 60s / warmup: none",
        "// Hold 30 s, rest 60 s · 10 s in reserve · on the forearms, elbows under the shoulders",
        "Plank, Bodyweight / 3x1 30s|60s / warmup: none",
        "",
        "",
        "// About 33 of your 60 min, warm-up included.",
        "## Full body",
        "// 2 reps in reserve · brace, push the floor away, bar close to your legs · rack",
        "Deadlift, Barbell / 3x5 150s / warmup: none",
        "// 2 reps in reserve · elbows close to your sides, chest to the bar: spares the left shoulder · barbell, rack",
        "Inverted Row, Bodyweight / 4x8-10 90s / warmup: none",
        "// 2 reps in reserve · palms facing, elbows tucked: spares the left shoulder",
        "Floor Press, Dumbbell / 3x8-10 90s / warmup: none",
        "// lower back pressed to the floor, move slowly",
        "Dead Bug, Bodyweight / 3x10 45s / warmup: none",
        "",
        "",
        "// About 50 of your 60 min, warm-up included.",
        "## Rowing",
        "// 30 min · easy pace (full sentences) · legs, then body, then arms; reverse it on the way back",
        "easy: Rowing / 1x1 1800s|0s / warmup: none",
        "// 15 min · 6 rounds of 60 s hard, 90 s easy · drive with the legs on each hard piece",
        "intervals: Rowing / 6x1 60s|90s auto / warmup: none",
    )
)


def decode(link):
    """The export a link carries, read as Liftosaur's Encoder_decode reads it (src/utils/encoder.ts)."""
    parts = urllib.parse.urlsplit(link)
    assert (parts.scheme, parts.netloc, parts.path) == ("https", "www.liftosaur.com", "/program"), link
    data = urllib.parse.parse_qs(parts.query, strict_parsing=True)["data"]
    url = base64.b64decode(data[0], validate=True).decode("ascii")
    assert url.startswith(PREFIX), url[:60]
    return json.loads(gzip.decompress(base64.b64decode(url[len(PREFIX) :], validate=True)).decode("utf-8"))


def full_text(weeks):
    """Liftosaur's PlannerProgram_generateFullText, written again from its source (plannerProgram.ts:655-680)."""
    text = ""
    for week in weeks:
        if week.get("description") is not None:
            text += "\n".join(f"// {line}" if line else "//" for line in week["description"].split("\n")) + "\n"
        text += f"# {week['name']}\n"
        for day in week["days"]:
            if day.get("description") is not None:
                text += "\n".join(f"// {line}" for line in day["description"].split("\n")) + "\n"
            text += f"## {day['name']}\n{day['exerciseText']}\n\n"
        text += "\n"
    return text


def shown(text):
    return text.strip("\n")


def sample_home():
    home = os.path.join(os.path.dirname(helpers.new_home()), "readme")
    env = {**os.environ, "VITRUVIAN_TODAY": DAY, "PYTHONDONTWRITEBYTECODE": "1"}
    env.pop("VITRUVIAN_NOW", None)
    subprocess.run([sys.executable, "-B", TOOL, home, "--today", DAY], check=True, capture_output=True, env=env)
    return home


def exercise_lines(text):
    return [line for line in text.splitlines() if line and not line.startswith(("//", "#"))]


class TableTest(unittest.TestCase):
    """data/liftosaur.json: round 51L's table of the catalog in Liftosaur, re-checked against Liftosaur's built-ins at
    e473a6cd (2026-12-17), the 218 its table holds."""

    @classmethod
    def setUpClass(cls):
        cls.t = liftosaur.table()
        cls.catalog = profile.exercises()

    def test_every_catalog_exercise_has_a_row(self):
        self.assertEqual(set(self.t["exercises"]), set(self.catalog))
        customs = [k for k, r in self.t["exercises"].items() if r.get("custom")]
        self.assertEqual((len(self.t["exercises"]) - len(customs), len(customs)), (99, 30))
        self.assertEqual(len(self.t["builtins"]), 218)

    def test_a_built_in_is_one_of_liftosaurs_and_a_custom_never_is(self):
        builtins = {name.lower() for name in self.t["builtins"]}
        for ex_id, row in self.t["exercises"].items():
            with self.subTest(ex_id=ex_id):
                self.assertEqual(row["name"].lower() in builtins, not row.get("custom"))
                self.assertIn(row.get("equipment", "Barbell"), self.t["equipment"])

    def test_every_name_is_safe_in_liftoscript(self):
        for ex_id, row in self.t["exercises"].items():
            with self.subTest(ex_id=ex_id):
                self.assertEqual(liftosaur.safe_name(row["name"]), row["name"])
                self.assertNotIn("_", liftosaur.custom_id(row["name"]))

    def test_a_borrowed_picture_is_a_built_ins(self):
        ids = set(self.t["builtins"].values())
        for row in (r for r in self.t["exercises"].values() if r.get("image")):
            with self.subTest(name=row["name"]):
                self.assertIn(row["image"][0], ids)
                self.assertIn(row["image"][1], self.t["equipment"].values())

    def test_each_hold_says_what_it_does(self):
        for ex_id, entry in self.catalog.items():
            with self.subTest(ex_id=ex_id):
                verb = self.t["exercises"][ex_id].get("verb")
                self.assertEqual(verb is not None, entry["kind"] == "hold")
                self.assertIn(verb, (None, "Hold", "Carry", "Push", "Drag"))

    def test_the_version_is_liftosaurs_latest_migration(self):
        self.assertEqual(self.t["version"], "20261101120000")


class SampleTest(unittest.TestCase):
    """The README's sample plan, as Liftosaur gets it."""

    @classmethod
    def setUpClass(cls):
        cls.home = sample_home()
        cls.out, cls.code = helpers.run(cls.home, "plan-liftosaur", "--qr", today=DAY)

    @property
    def export(self):
        return decode(self.out["link"])

    def test_the_link_holds_only_what_a_query_carries(self):
        """base64's +, / and = escaped as Liftosaur's own link escapes them (URLSearchParams): a + left bare reads
        as a space."""
        query = self.out["link"].removeprefix("https://www.liftosaur.com/program?data=")
        self.assertRegex(query, r"\A(?:[A-Za-z0-9]|%2B|%2F|%3D)+\Z")

    def test_the_text_is_the_sample(self):
        self.assertEqual(self.code, 0, self.out)
        self.assertEqual(self.out["text"], SAMPLE)

    def test_the_link_reads_back_to_the_text_shown(self):
        self.assertEqual(shown(full_text(self.export["program"]["weeks"])), self.out["text"])

    def test_it_is_liftosaurs_v2_export(self):
        e = self.export
        self.assertEqual((e["type"], e["version"], e["id"]), ("v2", "20261101120000", "vitruvian"))
        self.assertEqual(e["program"]["vtype"], "planner")
        self.assertEqual(e["program"]["name"], "Vitruvian plan")
        self.assertEqual([w["name"] for w in e["program"]["weeks"]], ["Week 1"])
        days = e["program"]["weeks"][0]["days"]
        self.assertEqual([d["name"] for d in days], ["Upper body", "Lower body", "Full body", "Rowing"])
        self.assertTrue(all(d["description"].startswith("About ") for d in days))
        self.assertEqual(set(e), {"type", "version", "id", "program", "settings"})
        self.assertEqual(e["settings"]["timer"], 180)

    def test_its_one_custom_exercise_rides_in_the_link(self):
        customs = self.export["settings"]["exercises"]
        self.assertEqual(list(customs), ["vitruvianfloorpress"])
        floor = customs["vitruvianfloorpress"]
        self.assertEqual((floor["vtype"], floor["name"], floor["isDeleted"]), ("custom_exercise", "Floor Press", False))
        self.assertEqual(floor["defaultEquipment"], "dumbbell")
        self.assertEqual(floor["meta"]["sortedEquipment"], ["dumbbell"])
        self.assertEqual(floor["reuseImageFrom"], {"id": "benchPress", "equipment": "dumbbell"})
        self.assertEqual(
            self.out["customs"], "Liftosaur has no Floor Press built in, so it comes in as an exercise of your own."
        )

    def test_no_load_and_no_rpe(self):
        for line in exercise_lines(self.out["text"]):
            with self.subTest(line=line):
                self.assertNotIn("@", line)
                self.assertNotRegex(line, r"\d\s*(?:lb|kg)\b|%")
                self.assertTrue(line.endswith(" / warmup: none"), line)

    def test_each_note_leads_with_the_effort(self):
        lines = self.out["text"].splitlines()
        for i, line in enumerate(lines):
            if not line or line.startswith(("//", "#")):
                continue
            note = lines[i - 1][3:] if lines[i - 1].startswith("// ") else ""
            with self.subTest(line=line):
                if "Dead Bug" in line:
                    # a dead bug has no reps in reserve: its cue leads
                    self.assertEqual(note, "lower back pressed to the floor, move slowly")
                elif "|" in line.split(" / ")[1] and "Rowing" not in line:
                    self.assertRegex(note, r"^Hold \d+ s, rest \d+ s · \d+ s in reserve")
                elif "Rowing" in line:
                    self.assertRegex(note, r"^\d+ min · ")
                else:
                    self.assertRegex(note, r"^\d reps? in reserve( · |$)")

    def test_gear_is_only_what_liftosaurs_line_doesnt_say(self):
        text = self.out["text"]
        self.assertIn(
            "// 2 reps in reserve · elbows tucked, bar to the lower chest: spares the left shoulder · rack\n"
            "Bench Press, Barbell / 4x6-8 120s / warmup: none",
            text,
        )
        self.assertNotIn("barbell, rack\nBench Press", text)
        self.assertIn("· barbell, rack\nInverted Row, Bodyweight", text)

    def test_the_same_exercise_twice_in_a_day_is_labeled(self):
        self.assertIn("easy: Rowing / 1x1 1800s|0s / warmup: none", self.out["text"])
        self.assertIn("intervals: Rowing / 6x1 60s|90s auto / warmup: none", self.out["text"])

    def test_the_code_reads_back_to_the_link(self):
        qr = self.out["qr"]
        n = qr["modules"] - 8
        # every dark module inside a quiet zone of 4 on each side
        self.assertTrue(all(4 <= x and x + w <= 4 + n and 4 <= y < 4 + n for x, y, w in qr["runs"]), qr["modules"])
        grid = [[False] * n for _ in range(n)]
        for x, y, w in qr["runs"]:
            for c in range(x - 4, x - 4 + w):
                grid[y - 4][c] = True
        self.assertEqual(qr_oracle.read(grid)[0], self.out["link"].encode("ascii"))
        self.assertEqual(self.out["too_long"], "")

    def test_the_panels_words(self):
        o = self.out
        self.assertEqual(o["title"], "Copy for Liftosaur")
        self.assertEqual(
            o["steps"],
            "On your phone, open Liftosaur (free, no account needed) › Import from link, and paste the link.",
        )
        self.assertEqual(
            o["privacy"],
            "Liftosaur's app reads the link on your phone and keeps the program there, and in your Liftosaur account "
            "if you're signed in. A browser that opens the link sends the training days to Liftosaur to show them. "
            "Vitruvian sends nothing itself.",
        )
        self.assertIn("Android", o["android"])
        self.assertIn("Safari", o["iphone"])
        self.assertEqual(o["copy"], "Copy link")

    def test_the_card_offers_it_beside_the_pdf(self):
        plan = helpers.run(self.home, "card", today=DAY)[0]["plan"]
        self.assertEqual((plan["pdf_link"], plan["liftosaur_link"]), ("Save plan as PDF", "Copy for Liftosaur"))

    def test_the_terminal_gets_text_and_link_without_the_code(self):
        out, code = helpers.run(self.home, "plan-liftosaur", today=DAY)
        self.assertEqual(code, 0)
        self.assertEqual((out["text"], out["link"]), (self.out["text"], self.out["link"]))
        self.assertNotIn("qr", out)

    def test_in_units_the_plan_isnt_written_in_there_is_none(self):
        """The sample's plan says "add 5 lb": in a metric window it asks for a rewrite, and offers no program."""
        card = helpers.run(self.home, "--units", "metric", "card", today=DAY)[0]["plan"]
        self.assertEqual(card["setup_changed"]["text"], "Your units changed")
        self.assertEqual(card["liftosaur_link"], "")
        out, code = helpers.run(self.home, "--units", "metric", "plan-liftosaur", today=DAY)
        self.assertEqual((code, out["error"]), (1, verbs_liftosaur.NO_PLAN))


class CopyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = sample_home()
        cls.out = helpers.run(cls.home, "plan-liftosaur", today=DAY)[0]

    def test_copy_puts_the_link_shown_on_the_clipboard(self):
        clip = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "clipboard")
        env = {"VITRUVIAN_WL_COPY": FAKE_COPY, "VITRUVIAN_CLIP_FILE": clip}
        out, code = helpers.run(self.home, "plan-liftosaur-copy", self.out["sha"], today=DAY, env=env)
        self.assertEqual((code, out["copied"]), (0, True), out)
        with open(clip, encoding="utf-8") as f:
            self.assertEqual(f.read(), self.out["link"])
        with open(clip + ".args", encoding="utf-8") as f:
            self.assertEqual(f.read().split(), ["--sensitive"])

    def test_a_link_no_longer_shown_is_never_copied(self):
        out, code = helpers.run(self.home, "plan-liftosaur-copy", "0123456789abcdef", today=DAY)
        self.assertEqual((code, out.get("error"), out.get("link")), (1, verbs_liftosaur.CHANGED, None))

    def test_a_test_copies_nothing(self):
        out, code = helpers.run(self.home, "plan-liftosaur-copy", self.out["sha"], today=DAY)
        self.assertEqual((code, out["copied"], out["link"]), (0, False, self.out["link"]))


class NoPlanTest(unittest.TestCase):
    def test_no_plan_no_button_and_no_program(self):
        home = coach_home()
        save_profile(home)
        self.assertEqual(helpers.run(home, "card")[0]["plan"]["liftosaur_link"], "")
        out, code = helpers.run(home, "plan-liftosaur")
        self.assertEqual((code, out["error"]), (1, verbs_liftosaur.NO_PLAN))
        out, code = helpers.run(home, "plan-liftosaur-copy", "0123456789abcdef")
        self.assertEqual((code, out["error"]), (1, verbs_liftosaur.NO_PLAN))

    def test_a_refused_plan_brings_no_button(self):
        home = coach_home()
        b = save_profile(home)
        out, _ = check(home, valid_plan(b, sessions=[{"name": "Day 1", "exercises": [exercise("nope", "Nope")]}]))
        self.assertFalse(out["ok"])
        self.assertEqual(helpers.run(home, "card")[0]["plan"]["liftosaur_link"], "")

    def test_a_plan_with_its_doses_in_its_own_words_has_nothing_for_sets(self):
        catalog = profile.exercises()
        own_words = {"format": 3, "sessions": [{"exercises": [{"id": "db_goblet_squat", "prescription": "3 x 10"}]}]}
        self.assertFalse(liftosaur.ready(own_words, catalog))
        self.assertFalse(liftosaur.ready({"format": 8, "sessions": []}, catalog))

    def test_an_older_plan_shown_as_saved_has_no_button(self):
        """A plan from before format 8, its doses in its own words, shows as saved with no Copy for Liftosaur: it has
        nothing to write Liftosaur's sets from."""
        home = coach_home()
        b = save_profile(home)
        out, _ = check(home, valid_plan(b, sessions=[{"name": "Day 1: full body", "exercises": [exercise()]}]))
        self.assertTrue(out["ok"], out)
        plans = os.path.join(home, "plans")
        path = os.path.join(plans, sorted(n for n in os.listdir(plans) if n.endswith(".json"))[-1])
        with open(path, encoding="utf-8") as f:
            older = json.load(f)
        older["format"] = 3
        for day in older["sessions"]:
            day["exercises"] = [
                {"id": e["id"], "name": e["name"], "prescription": "3 x 10", "workaround": "", "bad_weather": ""}
                for e in day["exercises"]
            ]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(older, f)
        as_saved = {"VITRUVIAN_PLANS_AS_SAVED": "1"}
        plan = helpers.run(home, "card", env=as_saved)[0]["plan"]
        self.assertEqual([e["prescription"] for e in plan["sessions"][0]["exercises"]], ["3 x 10"])
        self.assertEqual((plan["pdf_link"], plan["liftosaur_link"]), ("Save plan as PDF", ""))
        out, code = helpers.run(home, "plan-liftosaur", env=as_saved)
        self.assertEqual((code, out.get("error")), (1, verbs_liftosaur.NO_PLAN))


class WeekdaysTest(unittest.TestCase):
    def test_a_day_says_its_weekday_when_your_setup_names_them(self):
        home, out, code = saved_home(MON_THU)
        self.assertEqual(code, 0, out)
        self.assertEqual(helpers.run(home, "coach")[1], 0)
        sessions = [
            {"name": "Monday: upper body", "exercises": [exercise()]},
            {"name": "Thursday – lower body", "exercises": [exercise()]},
        ]
        out, code = check(home, valid_plan(read(home, "plan-brief.json"), sessions=sessions))
        self.assertEqual(code, 0, out)
        got, code = helpers.run(home, "plan-liftosaur")
        self.assertEqual(code, 0, got)
        days = decode(got["link"])["program"]["weeks"][0]["days"]
        self.assertEqual([d["name"] for d in days], ["Monday: Upper body", "Thursday: Lower body"])
        self.assertIn("## Monday: Upper body\n", got["text"])


class TooLongTest(unittest.TestCase):
    """The audit sample's six long days: a link past what a code holds (version 40 at level L, 2,953 bytes)."""

    def test_it_says_so_and_keeps_the_link(self):
        home = os.path.join(os.path.dirname(helpers.new_home()), "audit")
        env = {**os.environ, "VITRUVIAN_TODAY": DAY, "PYTHONDONTWRITEBYTECODE": "1"}
        env.pop("VITRUVIAN_NOW", None)
        tool = os.path.join(helpers.REPO, "tools", "sample_fixture.py")
        subprocess.run(
            [sys.executable, "-B", tool, home, "--audit", "--today", DAY], check=True, capture_output=True, env=env
        )
        out, code = helpers.run(home, "plan-liftosaur", "--qr", today=DAY)
        self.assertEqual(code, 0, out)
        self.assertGreater(len(out["link"]), 2953)
        self.assertIsNone(out["qr"])
        self.assertEqual(
            out["too_long"],
            "This plan's link is too long for a code to scan: copy the link and paste it into Import from link.",
        )
        self.assertEqual(shown(full_text(decode(out["link"])["program"]["weeks"])), out["text"])


class PrivacyTest(unittest.TestCase):
    """Only the training days leave: no body number, measurement, lab, food, summary, Limits, place or note."""

    def test_no_record_value_reaches_the_text_or_the_link(self):
        home = coach_home()
        limits = "The quokka bar feels odd on Tuesdays."
        note = "Bench 185 for 5. Rows on a wombat machine."
        b = save_profile(home, limits=limits, experience={"level": "3+", "note": note})
        p = valid_plan(b, sessions=[{"name": "Day 1: legs", "exercises": [exercise(cue="brace, then sit down")]}])
        out, _ = check(home, p)
        self.assertTrue(out["ok"], out)
        got, code = helpers.run(home, "plan-liftosaur")
        self.assertEqual(code, 0, got)
        carried = json.dumps(decode(got["link"]), ensure_ascii=False) + got["text"]
        markers = [
            limits,
            "quokka",
            note,
            "wombat",
            "185",
            HOME_GYM["where"]["place"],
            "Austin",
            p["food"],
            p["summary"],
        ]
        markers += (
            [str(b["details"].get("birth_year", "1980")), "1980"] if isinstance(b.get("details"), dict) else ["1980"]
        )
        with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
            values = [json.loads(line).get("value") for line in f if line.strip()]
        markers += [str(v) for v in values if isinstance(v, float) and not v.is_integer()]
        for marker in markers:
            with self.subTest(marker=marker[:40]):
                self.assertNotIn(marker, carried)

    def test_the_export_holds_only_the_programs_fields(self):
        home = sample_home()
        export = decode(helpers.run(home, "plan-liftosaur", today=DAY)[0]["link"])
        week = export["program"]["weeks"][0]
        self.assertEqual(set(week), {"name", "description", "days"})
        self.assertTrue(all(set(d) == {"name", "description", "exerciseText"} for d in week["days"]))
        self.assertTrue(all(line.startswith("- ") for line in week["description"].split("\n")))


class LinesTest(unittest.TestCase):
    """The rows a plan's exercises become, read in-process."""

    def test_a_line_break_of_any_kind_never_reaches_a_line(self):
        self.assertEqual(liftosaur.one_line("brace\nthen\r\nsit\u2028down"), "brace then sit down")

    def test_a_name_of_the_persons_own_is_safe_in_liftoscript(self):
        self.assertEqual(liftosaur.safe_name("Sled pull (heavy): 3/4, slow!"), "Sled pull heavy 3 4 slow")
        self.assertEqual(liftosaur.safe_name("::"), "Exercise")
        self.assertNotIn("_", liftosaur.custom_id("Farmer's walk_2"))

    def test_gear_left_to_say(self):
        catalog, labels = profile.exercises(), profile.equipment_labels()
        for ex_id, line, said in (
            ("barbell_bench_press", "Bench Press, Barbell", "rack"),
            ("barbell_hip_thrust", "Hip Thrust, Barbell", "rack, flat bench"),
            ("inverted_row", "Inverted Row, Bodyweight", "barbell, rack"),
            ("leg_press", "Leg Press, Leverage Machine", ""),
            ("rower_steady", "Rowing", ""),
            ("db_step_up", "Step up, Dumbbell", "flat bench"),
            ("plyo_box_step_up", "Step up, Bodyweight", "plyo box"),
            ("lat_pulldown", "Lat Pulldown, Cable", ""),
        ):
            with self.subTest(ex_id=ex_id):
                self.assertEqual(liftosaur.gear_note(line, {"id": ex_id}, catalog, labels), said)

    def test_labels_for_the_same_exercise_twice(self):
        rows = [
            {"name": "Rowing", "equipment": None, "effort_word": "easy"},
            {"name": "Rowing", "equipment": None, "effort_word": "intervals"},
            {"name": "Squat", "equipment": "Barbell", "effort_word": ""},
            {"name": "Squat", "equipment": "Barbell", "effort_word": ""},
            {"name": "Squat", "equipment": "Dumbbell", "effort_word": ""},
        ]
        self.assertEqual(liftosaur._labels(rows), ["easy", "intervals", "a", "b", ""])

    def test_a_cardio_twice_at_one_effort_is_lettered(self):
        rows = [{"name": "Cycling", "equipment": None, "effort_word": "easy"}] * 2
        self.assertEqual(liftosaur._labels(rows), ["a", "b"])

    def test_a_links_padding_is_escaped_as_liftosaurs_is(self):
        """base64 of ASCII text never holds a + or a /, but its padding does end in =: %3D, as URLSearchParams
        writes it."""
        padded = 0
        for n in range(6):
            query = liftosaur.link({"id": "x" * n}).removeprefix(liftosaur.LINK)
            with self.subTest(n=n):
                self.assertRegex(query, r"\A(?:[A-Za-z0-9]|%2B|%2F|%3D)+\Z")
            padded += query.endswith("%3D")
        self.assertGreater(padded, 0)

    def test_a_name_liftosaur_has_built_in_stays_liftosaurs(self):
        """An exercise of the plan's own named as one of Liftosaur's is Liftosaur's: a custom of that name would take
        it over in every program. Any other name comes in as a custom."""
        t = liftosaur.table()
        named = liftosaur._named({"id": "other", "name": "kettlebell swing"}, "lift", t)
        self.assertEqual(named[:3], ("Kettlebell Swing", None, False))
        named = liftosaur._named({"id": "other", "name": "Tire flip"}, "lift", t)
        self.assertEqual(named[:3], ("Tire flip", None, True))


class PlansTest(unittest.TestCase):
    """Plans the agent could write, through plan-check and the verb."""

    @classmethod
    def setUpClass(cls):
        cls.home = coach_home()
        equipment = {**HOME_GYM["equipment"], "rower": True, "outdoor_route": True}
        cls.b = save_profile(cls.home, limits="", equipment=equipment)

    def program(self, *exercises, name="Day 1: full body"):
        p = valid_plan(self.b, sessions=[{"name": name, "exercises": list(exercises)}])
        out, _ = check(self.home, p)
        self.assertTrue(out["ok"], out)
        got, code = helpers.run(self.home, "plan-liftosaur")
        self.assertEqual(code, 0, got)
        return got, decode(got["link"])

    def test_a_hold_a_cardio_and_a_custom_of_its_own(self):
        got, export = self.program(
            exercise("db_goblet_squat", "Goblet squat", cue="brace, then sit down between your heels"),
            {
                "id": "plank",
                "name": "Plank",
                "sets": 3,
                "seconds": 40,
                "rest_s": 45,
                "left_s": 10,
                "workaround": "",
                "bad_weather": "",
            },
            {
                "id": "db_farmer_carry",
                "name": "Dumbbell farmer carry",
                "sets": 3,
                "seconds": 40,
                "rest_s": 60,
                "left_s": 10,
                "workaround": "",
                "bad_weather": "",
            },
            cardio("outdoor_walk", "Outdoor walk", minutes=25, bad_weather="the same time on the rower"),
        )
        text = got["text"]
        self.assertIn(
            "// 2 reps in reserve · brace, then sit down between your heels\nGoblet Squat, Dumbbell / 3x8-10 90s", text
        )
        self.assertIn("// Hold 40 s, rest 45 s · 10 s in reserve\nPlank, Bodyweight / 3x1 40s|45s / warmup: none", text)
        self.assertIn("// Carry 40 s, rest 60 s · 10 s in reserve\nFarmer Carry, Dumbbell / 3x1 40s|60s", text)
        self.assertIn("// 25 min · easy pace (full sentences)\nOutdoor Walk / 1x1 1500s|0s / warmup: none", text)
        # the bad-weather line stays on the Plan tab
        self.assertNotIn("rower", text)
        self.assertEqual(sorted(export["settings"]["exercises"]), ["vitruvianfarmercarry", "vitruvianoutdoorwalk"])
        self.assertEqual(
            got["customs"],
            "Liftosaur has no Farmer Carry or Outdoor Walk built in, so they come in as exercises of your own.",
        )

    def test_without_a_cue_or_an_effort_no_note(self):
        dead_bug = {"id": "dead_bug", "name": "Dead bug", "sets": 3, "reps": 10, "rest_s": 45}
        got, _ = self.program({**dead_bug, "workaround": "", "bad_weather": ""})
        self.assertIn("## Full body\nDead Bug, Bodyweight / 3x10 45s / warmup: none", got["text"])
