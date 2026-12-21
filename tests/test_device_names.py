"""A device's own name, often its owner's ("Quokka Smith's iPhone"), never leaves the import that read it (round 79,
item 112). Apple Health's export, Health Auto Export's readings and its Summary, and Health Connect each bring a source
so named, beside a WHOOP export; nothing the window paints, no PDF, no Copy for your agent, no brief and no file
Vitruvian saves holds it. Health says "your iPhone", Review "HRV from your iPhone". A record an earlier version kept,
with the name in it, is said the same way. Every file is synthetic."""

import datetime as dt
import json
import os
import sys
import tempfile
import unittest
from xml.sax.saxutils import quoteattr

import helpers
import test_apple_health as ah
import test_hae_summary as ths
import test_health_connect as thc
import test_whoop as tw
from test_export import FAKE_BROWSER
from test_plan_answered import passed_home
from test_seamless import HAS_SHELL, NEEDS, journey
from vitruvian import device_words, store

sys.path.insert(0, os.path.join(helpers.REPO, "tools"))
import hae_fixture as hf  # noqa: E402

MARK = "Quokka"
PHONE = "Quokka Smith's iPhone"
WATCH = "Quokka Smith's Apple Watch"
# an app on the phone that writes to Health Connect, named for its owner
APP = "Quokka Smith's Steps"
TODAY = "2026-10-30"
CDT = dt.timezone(dt.timedelta(hours=-5))
# the device Apple records with each reading: a phone's, a watch's
PHONE_DEVICE = "<<HKDevice: 0x283b8c1e0>, name:iPhone, manufacturer:Apple Inc., model:iPhone, hardware:iPhone14,2>"
WATCH_DEVICE = "<<HKDevice: 0x283b8c2a0>, name:Apple Watch, manufacturer:Apple Inc., model:Watch, hardware:Watch6,1>"
HK = "HKQuantityTypeIdentifier"
STEPS = "On days your iPhone and another app both report steps, your iPhone's count is used."
RESTING = "On days your iPhone and WHOOP both report resting heart rate, your iPhone's reading is used."
HELD = "HRV from your iPhone · HRV (SDNN)"


def record(kind, value, day, unit, source, device):
    at = f"2026-10-{day:02d} 12:00:00 -0500"
    return (
        f'<Record type="{HK}{kind}" sourceName={quoteattr(source)} sourceVersion="17" device={quoteattr(device)} '
        f'unit="{unit}" creationDate="{at}" startDate="{at}" endDate="{at}" value="{value}"/>'
    )


def apple_export():
    """The phone's steps and resting heart rate for 20 days, its HRV, which waits, and the watch's."""
    lines = []
    for day in range(5, 25):
        lines.append(record("StepCount", 9000 + day, day, "count", PHONE, PHONE_DEVICE))
        lines.append(record("RestingHeartRate", 58, day, "count/min", PHONE, PHONE_DEVICE))
    for day in (10, 11, 12):
        lines.append(record("HeartRateVariabilitySDNN", 45, day, "ms", WATCH, WATCH_DEVICE))
    for day in (20, 21, 22):
        lines.append(record("HeartRateVariabilitySDNN", 41, day, "ms", PHONE, PHONE_DEVICE))
    lines.append(record("BodyMass", 200, 20, "lb", PHONE, PHONE_DEVICE))
    return ah.make_zip(lines)


def hae_readings():
    e = hf.Export()
    for day in (25, 26, 27, 28):
        e.reading("step_count", dt.datetime(2026, 10, day, 12, tzinfo=CDT), 8800, source=PHONE)
    e.reading("weight_body_mass", dt.datetime(2026, 10, 27, 7, tzinfo=CDT), 199.4, source=PHONE, units="lb")
    return ths.write(e)


def hae_summary():
    """Apple Health's own day: the phone's and the watch's steps summed, its name both of theirs."""
    e = hf.Export()
    for day in (1, 2, 3, 4):
        e.day("step_count", ths.day(day), 7000 + day, CDT, source=f"{PHONE}|{WATCH}")
        e.day("resting_heart_rate", ths.day(day), 57, CDT, source=WATCH)
    return ths.write(e)


def health_connect():
    """An app on the phone that writes steps for 15 of the phone's 20 days."""
    e = thc.hcf.Export()
    app = e.app("com.quokka.steps", APP)
    for day in range(10, 25):
        e.steps(thc.at(day, 9), thc.at(day, 18), 7000, app)
    e.weight(thc.at(26, 7), 90500.0, app)
    return thc.write(e)


def imported(home):
    for verb, path in (
        ("import-apple-health", apple_export()),
        ("import-health-auto-export", hae_readings()),
        ("import-health-auto-export", hae_summary()),
        ("import-health-connect", health_connect()),
        ("import-whoop", tw.write(tw.month())),
    ):
        out, code = helpers.run(home, verb, path, check=False)
        assert code == 0, (verb, out)


def env():
    fake_home = tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"])
    return {"HOME": fake_home, "VITRUVIAN_BROWSERS": FAKE_BROWSER}


def saved_with_mark(home):
    """Every file in the data folder that holds the mark, by its path in it."""
    out = []
    for folder, _dirs, names in os.walk(home):
        for name in names:
            path = os.path.join(folder, name)
            with open(path, "rb") as f:
                if MARK.encode() in f.read():
                    out.append(os.path.relpath(path, home))
    return sorted(out)


# every verb whose words reach the window, a PDF, Copy for your agent or an agent's brief
VERBS = (
    ("card",),
    ("readers",),
    ("ask-brief",),
    ("plan-brief",),
    ("ask-values", "steps"),
    ("ask-values", "resting_hr"),
    ("ask-values", "hrv_sdnn"),
    ("ask-weekly", "steps"),
    ("ask-change", "steps", "--from", "2026-10-01"),
    ("export-copy",),
    ("export-pdf",),
)


def said(home):
    out = {}
    for args in VERBS:
        got, code = helpers.run(home, *args, env=env(), today=TODAY, check=False)
        out[" ".join(args)] = (code, got)
    return out


class EveryExportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, _ = passed_home()
        imported(cls.home)
        cls.said = said(cls.home)

    def test_every_import_kept_its_readings(self):
        got, _ = store.Store(self.home).read_index()
        sources = {e.get("source") for e in got if e.get("source_name")}
        self.assertTrue({"apple_health", "health_auto_export", "health_connect", "whoop"} <= sources, sources)

    def test_no_verb_says_the_name(self):
        for verb, (code, out) in self.said.items():
            self.assertLessEqual(code, 1, verb)
            self.assertNotIn(MARK, json.dumps(out, ensure_ascii=False), verb)

    def test_the_record_pdf_holds_no_name(self):
        # the plan's PDF holds the plan alone, which an agent writes from plan-brief (checked above)
        code, out = self.said["export-pdf"]
        self.assertEqual(code, 0, out)
        with open(out["pdf"], encoding="utf-8") as f:
            self.assertNotIn(MARK, f.read())

    def test_no_saved_file_holds_the_name(self):
        self.assertEqual(saved_with_mark(self.home), [])

    def test_health_says_each_device_by_its_kind(self):
        flags = self.said["card"][1]["health"]["daily_flags"]
        self.assertIn(STEPS, flags)
        self.assertIn(RESTING, flags)

    def test_the_held_hrv_is_your_iphones(self):
        rows = [r["name"] for r in self.said["card"][1]["held"]["rows"]]
        self.assertEqual(rows, [HELD] * 3)


class EarlierRecordTest(unittest.TestCase):
    """A record an earlier version kept, with each device's own name in it: said by kind, and its held days, once
    written again, keep no name."""

    def setUp(self):
        self.home, _ = passed_home()
        days = [f"2026-10-{n:02d}" for n in range(5, 25)]
        rows = [
            helpers.entry("steps", 9000, d, "apple_health", unit="count", source_name=PHONE, key=f"steps|{d}")
            for d in days
        ] + [
            helpers.entry("steps", 7000, d, "health_connect", unit="count", source_name="Steps", key=f"x|steps|{d}")
            for d in days[5:]
        ]
        got, _ = store.Store(self.home).read_index()
        helpers.write_index(self.home, got + rows)
        held = {
            "document": "export.zip",
            "entries": [
                helpers.entry(
                    "hrv_sdnn",
                    41,
                    "2026-10-21",
                    "apple_health",
                    unit="ms",
                    source_name=PHONE,
                    key=f"hrv_sdnn|2026-10-21|{PHONE}",
                ),
                helpers.entry(
                    "hrv_sdnn",
                    43,
                    "2026-10-22",
                    "apple_health",
                    unit="ms",
                    source_name=PHONE,
                    key=f"hrv_sdnn|2026-10-22|{PHONE}",
                ),
            ],
            "discarded": [f"hrv_sdnn|2026-10-20|{PHONE}"],
        }
        with open(os.path.join(self.home, "held-import.json"), "w", encoding="utf-8") as f:
            json.dump(held, f)

    def test_no_verb_says_the_name(self):
        for verb, (code, out) in said(self.home).items():
            self.assertLessEqual(code, 1, verb)
            self.assertNotIn(MARK, json.dumps(out, ensure_ascii=False), verb)
            if verb == "export-pdf":
                with open(out["pdf"], encoding="utf-8") as f:
                    self.assertNotIn(MARK, f.read())
        # the record's lines stay as an earlier version wrote them (append-only), and the held days until written again
        self.assertEqual(saved_with_mark(self.home), ["held-import.json", "index.jsonl"])

    def test_health_and_review_say_kinds(self):
        card, _ = helpers.run(self.home, "card", today=TODAY)
        self.assertIn(STEPS, card["health"]["daily_flags"])
        self.assertNotIn(MARK, json.dumps(card, ensure_ascii=False))
        self.assertEqual([r["name"] for r in card["held"]["rows"]], [HELD] * 2)

    def test_held_days_written_again_keep_no_name(self):
        out, code = helpers.run(self.home, "drop", "held-import", "1", check=False)
        self.assertEqual(code, 0, out)
        with open(os.path.join(self.home, "held-import.json"), encoding="utf-8") as f:
            held = json.load(f)
        self.assertNotIn(MARK, json.dumps(held, ensure_ascii=False))
        # the day discarded before stays discarded, and the one just dropped joins it
        self.assertEqual([k.split("|")[1] for k in held["discarded"]], ["2026-10-20", "2026-10-21"])

    def test_the_same_reading_imported_again_is_the_one_kept(self):
        # a weigh-in's key names its device: kept as an earlier version kept it, the name where the token is now
        path = ah.make_zip([record("BodyMass", 200, 20, "lb", PHONE, PHONE_DEVICE)])
        out, code = helpers.run(self.home, "import-apple-health", path, check=False)
        self.assertEqual(code, 0, out)
        got, _ = store.Store(self.home).read_index()
        weighed = [e for e in got if e["metric"] == "weight" and e.get("source") == "apple_health"]
        self.assertEqual(len(weighed), 1)
        mark = helpers.token("your iPhone", PHONE)
        self.assertTrue(weighed[0]["key"].endswith("|" + mark), weighed[0]["key"])
        kept = dict(weighed[0], key=weighed[0]["key"].replace(mark, PHONE), source_name=PHONE)
        helpers.write_index(self.home, [kept if e is weighed[0] else e for e in got])
        out, code = helpers.run(self.home, "import-apple-health", path, check=False)
        self.assertEqual(code, 0, out)
        after, _ = store.Store(self.home).read_index()
        self.assertEqual(len(after), len(got))


def earlier(home, metric, value, days, source, name, unit):
    """Values an earlier version kept, each with its device's own name, in its key too."""
    got, _ = store.Store(home).read_index()
    rows = []
    for n in days:
        day = f"2026-10-{n:02d}"
        rows.append(
            helpers.entry(metric, value, day, source, unit=unit, source_name=name, key=f"{metric}|{day}|{name}")
        )
    helpers.write_index(home, got + rows)


def daily(home, mid):
    card, _ = helpers.run(home, "card", today=TODAY)
    return card["health"], next(r for r in card["health"]["daily"] if r["id"] == mid)


class OneDeviceTest(unittest.TestCase):
    """A device an earlier version kept by name and the same device imported since, by its token, are one device: its
    days add up, and its HRV's 30 days are all its own."""

    def setUp(self):
        self.home, _ = passed_home()

    def test_steps_from_both_count_as_one_device(self):
        earlier(self.home, "steps", 9000, range(5, 15), "apple_health", PHONE, "count")
        earlier(self.home, "steps", 7000, range(5, 20), "health_connect", "Steps", "count")
        path = ah.make_zip([record("StepCount", 9100, n, "count", PHONE, PHONE_DEVICE) for n in range(15, 25)])
        helpers.run(self.home, "import-apple-health", path)
        # the phone's 20 days lead the app's 15: no third device, and the phone's count is used each day
        health, steps = daily(self.home, "steps")
        self.assertEqual(health["daily_flags"], [STEPS])
        self.assertEqual(steps["mean30"], "9,050")

    def test_hrvs_30_days_from_both_are_one_watchs(self):
        earlier(self.home, "hrv_sdnn", 45, range(5, 15), "apple_health", WATCH, "ms")
        path = ah.make_zip(
            [record("HeartRateVariabilitySDNN", 55, n, "ms", WATCH, WATCH_DEVICE) for n in range(15, 25)]
        )
        helpers.run(self.home, "import-apple-health", path)
        self.assertEqual(daily(self.home, "hrv_sdnn")[1]["mean30"], "50 ms")

    def test_a_renamed_phone_is_its_model(self):
        """A phone renamed past its words is still an iPhone, by the device Apple records, its first reading's none."""
        lines = [record("StepCount", 9000, 5, "count", "Q1", "")]
        lines += [record("StepCount", 9000, n, "count", "Q1", PHONE_DEVICE) for n in range(6, 25)]
        helpers.run(self.home, "import-apple-health", ah.make_zip(lines))
        got, _ = store.Store(self.home).read_index()
        kept = {e["source_name"] for e in got if e["metric"] == "steps"}
        self.assertEqual(kept, {helpers.token("your iPhone", "Q1")})

    def test_two_of_one_kind_say_the_rule(self):
        earlier(self.home, "steps", 7000, range(5, 25), "health_connect", "Steps A", "count")
        earlier(self.home, "steps", 6000, range(10, 25), "health_connect", "Steps B", "count")
        self.assertEqual(
            daily(self.home, "steps")[0]["daily_flags"],
            ["On days more than one device or app reports steps, the one with more days of steps is used."],
        )


class KindTest(unittest.TestCase):
    """Each kind, from what the export says of a device, else what its name says, else "a device"."""

    def test_from_the_name(self):
        for name, kind in (
            (PHONE, "your iPhone"),
            (WATCH, "your Apple Watch"),
            ("Quokka's Galaxy Watch", "your watch"),
            ("Quokka's Phone", "your phone"),
            ("WHOOP", "WHOOP"),
            ("Lose It!", "a device"),
            (f"{PHONE}|{WATCH}", "Apple Health"),
            (f"{PHONE}|Quokka's old iPhone", "your iPhone"),
        ):
            self.assertEqual(device_words.kind(name), kind, name)

    def test_from_the_device_apple_records(self):
        self.assertEqual(device_words.of_apple("Q1", PHONE_DEVICE), "your iPhone")
        self.assertEqual(device_words.of_apple("Q1", WATCH_DEVICE), "your Apple Watch")
        self.assertEqual(device_words.of_apple("Q1", "<<HKDevice>, name:Body+, model:WBS05>"), "a device")

    def test_health_connects_apps(self):
        self.assertEqual(device_words.of_app("WHOOP"), "WHOOP")
        self.assertEqual(device_words.of_app(PHONE), "another app")

    def test_the_token_keeps_the_kind_and_a_mark(self):
        kept = device_words.token(PHONE, "your iPhone")
        self.assertEqual(kept, helpers.token("your iPhone", PHONE))
        self.assertEqual(device_words.identity(kept), device_words.identity(PHONE))
        self.assertEqual(device_words.token(kept), kept)


PAGES = """
        { until: rig.settled, quiet: 3 },
        function () { rig.say("health", rig.texts()); panel.go("records"); },
        { until: rig.settled, quiet: 3 },
        function () { rig.say("records", rig.texts()); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class WindowTest(unittest.TestCase):
    def test_the_window_paints_kinds_and_no_name(self):
        home, _ = passed_home()
        imported(home)
        m = journey(home, "health", PAGES, env={"VITRUVIAN_TODAY": TODAY})
        self.assertNotIn("miss", m)
        self.assertNotIn(MARK, m["health"] + m["records"])
        self.assertIn(STEPS, m["health"])
        # the row's name, painted in its pieces
        self.assertIn("HRV from your iPhone | · | HRV (SDNN)", m["records"])


if __name__ == "__main__":
    unittest.main()
