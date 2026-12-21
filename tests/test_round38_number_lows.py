"""Round 38's lows on numbers: what a reading, a weigh-in, a plan's gate or a line in the window says is true of the
rule it applies and of the record it reads. Every value is synthetic."""

import datetime as dt
import json
import unittest

import helpers
from helpers import entry
from vitruvian import brief, card, daily, notes, store, units
from vitruvian.record import Record

TODAY = "2026-10-30"


def home_with(*rows):
    home = helpers.new_home()
    helpers.write_index(home, [entry("height", 180.0, "2026-01-01", "onboarding"), *rows])
    return home


def weights(home):
    got, _ = store.Store(home).read_index()
    return [round(e["value"], 1) for e in got if e["metric"] == "weight"]


def check(home, values, units="us", confirm=()):
    payload = {"dry_run": True, "values": values, "confirm": helpers.answers(values, confirm)}
    out, code = helpers.run(home, "--units", units, "checkin-save", json.dumps(payload))
    assert code == 0, out
    return out["results"]


def plan_brief(home):
    out, _ = helpers.run(home, "plan-brief", today=TODAY)
    with open(out["path"], encoding="utf-8") as f:
        return json.load(f)


class AllowableTest(unittest.TestCase):
    """A-8: two waist readings half an inch apart were told they "differ by more than 0.5 in", the 1.2 cm rule shown
    rounded up: the limit said is never more than the one applied."""

    def test_half_an_inch_apart_is_more_than_the_limit_said(self):
        res = check(home_with(), {"waist": {"readings": ["36", "36 1/2"], "unit": "in"}})["waist"]
        self.assertEqual(res["status"], "needs_third", res)
        self.assertEqual(res["reason"], "The two readings differ by more than 0.47 in: take a third.")

    def test_metric_says_the_rule_itself(self):
        res = check(home_with(), {"waist": {"readings": ["90", "91.3"], "unit": "cm"}}, units="metric")["waist"]
        self.assertEqual(res["reason"], "The two readings differ by more than 1.2 cm: take a third.")

    def test_the_check_in_says_the_same_limit(self):
        out, _ = helpers.run(home_with(), "--units", "us", "card")
        allowed = {s["id"]: s["allowable"] for s in out["checkin"]["sites"]}
        self.assertEqual(allowed["waist"], "0.47 in")
        # 0.5 cm, the floor, is 0.197 in: never "0.2 in", which two readings 0.2 in apart are more than
        self.assertEqual(allowed["wrist"], "0.19 in")


class WeighInTest(unittest.TestCase):
    """A-7: after 30 days without a weigh-in, 41 for 91 saved unasked; G-6: 91 lb after 201.2 lb asked only for Enter
    again, never "lb or kg?"."""

    def test_a_far_weight_after_40_days_asks(self):
        home = home_with(entry("weight", 90.7, "2026-09-20", "quick"))
        out, _ = helpers.run(home, "--units", "metric", "log-weight", "41")
        self.assertEqual((out["ok"], out["status"]), (False, "confirm"), out)
        self.assertEqual(out["reason"], "Last reading was 90.7 kg on Sep 20.")
        self.assertEqual(weights(home), [90.7])
        out, _ = helpers.run(home, "--units", "metric", "log-weight", "41", "--confirm")
        self.assertTrue(out["ok"], out)

    def test_the_other_unit_is_asked_lb_or_kg(self):
        home = home_with(entry("weight", 201.2 * 0.45359237, "2026-10-23", "quick"))
        out, _ = helpers.run(home, "--units", "us", "log-weight", "91", "lb")
        self.assertEqual((out["ok"], out["status"]), (False, "ask"), out)
        self.assertEqual(out["reason"], "Is that 91 lb or 91 kg?")
        self.assertEqual(
            out["choices"],
            [
                {"label": "91 lb", "unit": "lb", "readings": ["91"]},
                {"label": "91 kg", "unit": "kg", "readings": ["91"]},
            ],
        )
        # Enter again asks again: only a choice saves
        out, _ = helpers.run(home, "--units", "us", "log-weight", "91", "lb")
        self.assertEqual(out["status"], "ask", out)
        out, _ = helpers.run(home, "--units", "us", "log-weight", "91", "kg", "--confirm")
        self.assertTrue(out["ok"], out)
        self.assertEqual(weights(home), [91.3, 91.0])

    def test_the_check_in_asks_it_too(self):
        home = home_with(entry("weight", 201.2 * 0.45359237, "2026-10-23", "quick"))
        res = check(home, {"weight": {"readings": ["91"], "unit": "lb"}})["weight"]
        self.assertEqual((res["status"], res["reason"]), ("ask", "Is that 91 lb or 91 kg?"), res)

    def test_a_near_weight_saves(self):
        home = home_with(entry("weight", 90.7, "2026-09-20", "quick"))
        out, _ = helpers.run(home, "--units", "metric", "log-weight", "91")
        self.assertTrue(out["ok"], out)


class WeighInGateTest(unittest.TestCase):
    """A-3: a waist measured today beside a weigh-in 30 days old was told "Make a plan waits for a current waist". The
    line under Make a plan names what is old, and never holds it back (round 63, amends D178)."""

    def test_an_old_weigh_in_is_named(self):
        home = home_with(entry("weight", 95.0, "2026-09-30", "quick"), entry("waist", 100.0, TODAY))
        coach = helpers.run(home, "card", today=TODAY)[0]["coach"]
        self.assertEqual((coach["enabled"], coach["reason"]), (True, ""))
        nudge = {
            "text": "Your weight is from Sep 30. A check-in would sharpen this plan",
            "link": "Start check-in \u203a",
        }
        self.assertEqual(coach["nudges"], [{**nudge, "action": "checkin"}])

    def test_an_old_waist_is_still_the_waist(self):
        home = home_with(entry("weight", 95.0, TODAY, "quick"), entry("waist", 100.0, "2026-09-01"))
        coach = helpers.run(home, "card", today=TODAY)[0]["coach"]
        self.assertTrue(coach["nudges"], coach)
        self.assertTrue(coach["nudges"][0]["text"].startswith("Your waist is from Sep 1."), coach)


class UnderweightTest(unittest.TestCase):
    """A-4: at BMI 15.4 Body led with fat to lose, the brief asked the plan to account for it, and nothing said the
    weight itself was low."""

    def setUp(self):
        rows = [entry("weight", 50.0, f"2026-10-{n}", "quick") for n in (28, 29, 30)]
        self.home = home_with(*rows, entry("waist", 82.0, "2026-10-29"))

    def test_body_says_the_bmi_is_low(self):
        body = helpers.run(self.home, "card", today=TODAY)[0]["body"]
        self.assertEqual(body["headline_note"], card.LOW_BMI_NOTE)

    def test_the_brief_holds_no_fat_to_lose(self):
        got = plan_brief(self.home)
        self.assertEqual(got["hold"], brief.LEAN_BMI_LINE)
        self.assertNotIn("fat_to_lose", got["gaps"])
        self.assertNotIn("fat_to_lose", [r["id"] for r in got["to_account"]])

    def test_at_17_an_adults_bmi_line_is_not_said(self):
        out, code = helpers.run(self.home, "details-save", json.dumps({"birth_year": "2009"}), today=TODAY)
        self.assertEqual(code, 0, out)
        body = helpers.run(self.home, "card", today=TODAY)[0]["body"]
        self.assertNotEqual(body["headline_note"], card.LOW_BMI_NOTE)

    def test_a_bmi_over_it_keeps_the_old_line(self):
        rows = [entry("weight", 75.0, f"2026-10-{n}", "quick") for n in (28, 29, 30)]
        home = home_with(*rows, entry("waist", 95.0, "2026-10-29"))
        body = helpers.run(home, "card", today=TODAY)[0]["body"]
        self.assertNotEqual(body["headline_note"], card.LOW_BMI_NOTE)


class MovedScanTest(unittest.TestCase):
    """A-5: a 12.0% DEXA scan, then 2.5 kg more on the scale, read "measured: DEXA scan" at 14.7% in the brief."""

    def scan_home(self, later_kg):
        scan = entry("body_fat_pct", 12.0, "2026-10-20", "document", doc={"sha256": "0" * 64, "name": "dexa-scan.pdf"})
        rows = [entry("weight", 80.0, "2026-10-20", "quick"), scan, entry("waist", 84.0, "2026-10-20")]
        rows += [entry("weight", later_kg, f"2026-10-{n}", "quick") for n in (28, 29, 30)]
        return home_with(*rows)

    def test_a_moved_scan_says_its_own_figure(self):
        got = plan_brief(self.scan_home(82.5))
        self.assertEqual(got["body_fat"]["pct"], "14.7%")
        self.assertEqual(
            got["body_fat"]["label"],
            "DEXA scan, 2026-10-20 measured 12.0%; this figure is that scan moved by your weight since",
        )
        self.assertEqual(got["gaps"]["basis"], "measured body fat moved by your weight since")

    def test_an_unmoved_scan_is_measured(self):
        got = plan_brief(self.scan_home(80.0))
        self.assertEqual(got["body_fat"]["label"], "measured: DEXA scan, 2026-10-20")
        self.assertEqual(got["gaps"]["basis"], "measured body fat")


class TwiceSyncedReadingTest(unittest.TestCase):
    """A-6: a cuff that syncs to Apple Health and Health Connect put each reading in the record twice, and two readings
    raised the 14-day line that needs four."""

    def rows(self, mornings):
        rows = []
        for day in mornings:
            stamp = f"2026-10-{day}T07:00:00-05:00"
            for source in ("apple_health", "health_connect"):
                rows.append(entry("bp_systolic", 135.0, stamp, source, "mmHg"))
                rows.append(entry("bp_diastolic", 85.0, stamp, source, "mmHg"))
        return rows

    def test_a_reading_counts_once(self):
        home = home_with(*self.rows((28, 29)))
        record = Record(store.Store(home).read_index()[0], dt.date(2026, 10, 30))
        self.assertFalse(notes.bp_note(record, dt.date(2026, 10, 30)))
        lines = [n["text"] for n in helpers.run(home, "card", today=TODAY)[0]["health"]["notes"]]
        self.assertNotIn(notes.BP_NOTE, lines)
        rows = {r["id"]: r for r in plan_brief(home)["daily_ideals"]}
        self.assertEqual(rows["bp_systolic"]["readings_30_days"], 2)

    def test_a_reading_with_two_values_keeps_the_higher(self):
        stamp = "2026-10-28T07:00:00-05:00"
        rows = [entry("bp_systolic", 130.0, stamp, "apple_health"), entry("bp_systolic", 135.0, stamp, "whoop")]
        self.assertEqual([e["value"] for e in daily.once_an_instant(rows)], [135.0])

    def test_four_readings_still_raise_it(self):
        home = home_with(*self.rows((25, 26, 27, 28)))
        record = Record(store.Store(home).read_index()[0], dt.date(2026, 10, 30))
        self.assertTrue(notes.bp_note(record, dt.date(2026, 10, 30)))


class SecondDeviceTest(unittest.TestCase):
    """G-8: a WHOOP import beside an Apple Watch's days moved resting heart rate from 60 to 57 bpm, and nothing named
    the device that counts."""

    def days(self, source, name, bpm, first=1, last=30):
        return [
            entry("resting_hr", bpm, f"2026-10-{n:02d}", source, "bpm", source_name=name) for n in range(first, last)
        ]

    def health(self, *rows):
        return helpers.run(home_with(*rows), "card", today=TODAY)[0]["health"]

    def test_the_device_that_counts_is_named(self):
        # WHOOP has the more days; each device by its kind, never its own name (round 79, item 112)
        health = self.health(*self.days("apple_health", "Apple Watch", 60.0, 2), *self.days("whoop", "WHOOP", 57.0))
        line = "On days WHOOP and your Apple Watch both report resting heart rate, WHOOP's reading is used."
        self.assertIn(line, health["daily_flags"])
        # and it is the one the average reads
        row = next(r for r in health["daily"] if r["id"] == "resting_hr")
        self.assertEqual(row["mean30"], "57 bpm")

    def test_one_device_says_nothing(self):
        health = self.health(*self.days("apple_health", "Apple Watch", 60.0))
        self.assertEqual(health["daily_flags"], [])

    def test_devices_that_never_share_a_day_say_nothing(self):
        rows = self.days("apple_health", "Apple Watch", 60.0, 1, 10) + self.days("whoop", "WHOOP", 57.0, 10, 30)
        self.assertEqual(self.health(*rows)["daily_flags"], [])


class TshUnitTest(unittest.TestCase):
    """G-10: a report's "2.10 mIU/L" showed as "2.10 µIU/mL", the same number in a unit the paper never printed."""

    def test_miu_per_liter_is_spelled_as_printed(self):
        self.assertEqual(units.lab_unit("mIU/L"), "mIU/L")
        self.assertEqual(units.lab_unit("uIU/mL"), "\u00b5IU/mL")

    def test_health_shows_the_unit_the_report_printed(self):
        lab = entry("tsh", 2.1, "2026-10-20", "document", "mIU/L", orig={"value": "2.10", "unit": "mIU/L"})
        text = json.dumps(helpers.run(home_with(lab), "card", today=TODAY)[0]["health"], ensure_ascii=False)
        self.assertIn("mIU/L", text)
        self.assertNotIn("\u00b5IU/mL", text)


if __name__ == "__main__":
    unittest.main()
