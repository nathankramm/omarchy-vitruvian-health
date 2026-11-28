"""D164: the daily ideals, judged on the 30-day average against tests/oracle_vitruvian.py, with their
doctor line, soft flag, HRV's own trend, the brief, plan-check and Definitions."""

import json
import os
import unittest

import helpers
import oracle_vitruvian as oracle
import scenarios
from scenarios import d

UNITS = {"resting_hr": "bpm", "bp_systolic": "mmHg", "bp_diastolic": "mmHg", "sleep_total": "min", "steps": "count"}
DAILY = ("resting_hr", "hrv_sdnn", "hrv_rmssd", "bp_systolic", "bp_diastolic", "sleep_total", "steps")


def days(metric, values, unit=None, device="Sample Watch"):
    """One reading a day, the newest first (d(0) is today)."""
    return [
        helpers.entry(
            metric,
            v,
            d(i),
            "apple_health",
            unit=unit or UNITS.get(metric, "ms"),
            key=f"{metric}|{d(i)}|{device}",
            source_name=device,
        )
        for i, v in enumerate(values)
    ]


def card_with(entries):
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only() + entries)
    card, _ = helpers.run(home, "card")
    return home, card


def steps_from(source, value, day, **kw):
    return helpers.entry("steps", value, day, source, unit="count", **kw)


def row(card, rid):
    return next(r for r in card["health"]["daily"] if r["id"] == rid)


def brief_of(home):
    out, code = helpers.run(home, "plan-brief")
    assert code == 0, out
    with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
        b = json.load(f)
    return {r["id"]: r for r in b["daily_ideals"]}, b


class BoundaryTest(unittest.TestCase):
    """Every boundary, against the oracle, on a 30-day average made of one value."""

    def judged(self, metric, value):
        home, _ = card_with(days(metric, [value] * 30))
        ideals, _ = brief_of(home)
        return ideals[metric]

    def check(self, metric, value, want):
        got = self.judged(metric, value)
        self.assertEqual(oracle.daily_met(metric, value), want, (metric, value))
        self.assertEqual(got["met"], want, (metric, value))

    def test_resting_heart_rate(self):
        self.check("resting_hr", 60, True)
        self.check("resting_hr", 61, False)
        self.check("resting_hr", 40, True)

    def test_the_doctor_line_at_30_bpm(self):
        at = self.judged("resting_hr", 30)
        above = self.judged("resting_hr", 31)
        self.assertEqual((oracle.rhr_doctor(30), oracle.rhr_doctor(31)), (True, False))
        self.assertEqual(
            at["doctor"],
            "Your 30-day average resting heart rate is 30 bpm or less. Consider checking with your doctor.",
        )
        self.assertEqual(above["doctor"], "")
        # a low value is never marked as bad: 30 bpm still meets "≤ 60 bpm"
        self.assertTrue(at["met"])

    def test_blood_pressure(self):
        self.check("bp_systolic", 119, True)
        self.check("bp_systolic", 120, False)
        self.check("bp_diastolic", 79, True)
        self.check("bp_diastolic", 80, False)

    def test_sleep(self):
        for hours, want in ((6.9, False), (7.0, True), (8.9, True), (9.0, False)):
            self.check("sleep_total", round(hours * 60), want)

    def test_long_sleep_is_a_neutral_flag(self):
        flag = self.judged("sleep_total", 540)["soft_flag"]
        self.assertTrue(oracle.long_sleep(540))
        self.assertEqual(flag, "Your sleep averages 9 h or more, outside the 7–9 h ideal. Don't cut sleep to reach it.")
        self.assertEqual(self.judged("sleep_total", 534)["soft_flag"], "")
        for word in ("too much", "too long", "cut back", "reduce"):
            self.assertNotIn(word, flag.lower())

    def test_steps(self):
        self.check("steps", 7999, False)
        self.check("steps", 8000, True)
        self.check("steps", 30000, True)

    def test_hrv_never_gets_met(self):
        for metric in ("hrv_sdnn", "hrv_rmssd"):
            for value in (5, 40, 200):
                got = self.judged(metric, value)
                self.assertIsNone(got["met"], (metric, value))
                self.assertEqual((got["ideal"], got["direction"]), ("Your own trend", "own_trend"))
        _, card = card_with(days("hrv_sdnn", [40] * 30))
        self.assertIsNone(row(card, "hrv_sdnn")["met"])


class MeanNotLatestTest(unittest.TestCase):
    """The ideal is judged on the 30-day average, never one day."""

    def test_a_good_latest_day_does_not_meet_it(self):
        home, card = card_with(days("resting_hr", [55] + [70] * 29))
        r = row(card, "resting_hr")
        self.assertEqual((r["mean30"], r["met"]), ("70 bpm", False))
        # the latest day is in the brief only (D166)
        _, b = brief_of(home)
        self.assertEqual(b["wearables_30_days"][0]["latest"], "55 bpm")

    def test_a_bad_latest_day_does_not_miss_it(self):
        _, card = card_with(days("steps", [2000] + [9000] * 29))
        self.assertTrue(row(card, "steps")["met"])

    def test_older_than_30_days_does_not_count(self):
        _, card = card_with(days("resting_hr", [58] * 30 + [90] * 20))
        self.assertTrue(row(card, "resting_hr")["met"])

    def test_the_blood_pressure_row_needs_both(self):
        _, card = card_with(days("bp_systolic", [118] * 30) + days("bp_diastolic", [82] * 30))
        r = row(card, "bp")
        self.assertEqual((r["ideal"], r["met"]), ("< 120/80 mmHg", False))
        _, card = card_with(days("bp_systolic", [118] * 30) + days("bp_diastolic", [78] * 30))
        self.assertTrue(row(card, "bp")["met"])


class OwnTrendTest(unittest.TestCase):
    """HRV: compared only with its own 30-day average from the same source and device."""

    def test_the_mean_is_the_latest_device_only(self):
        watch = days("hrv_sdnn", [50] * 30)
        other = days("hrv_sdnn", [90] * 10, device="Other Ring")
        for e in other:
            e["date"] = e["date"][:10] + "T06:00:00-05:00"
        home, card = card_with(watch + other)
        r = row(card, "hrv_sdnn")
        self.assertEqual(r["mean30"], "90 ms", "the latest is the ring's: only the ring's readings count")
        self.assertEqual(r["ideal"], "Your own trend")
        self.assertEqual(brief_of(home)[0]["hrv_sdnn"]["trend"], "latest at your average")

    def test_latest_against_the_mean(self):
        """D165: the words are in the brief only; Health's cell reads just "Your own trend"."""
        home, card = card_with(days("hrv_sdnn", [60] + [50] * 29))
        self.assertEqual(row(card, "hrv_sdnn")["ideal"], "Your own trend")
        self.assertEqual(brief_of(home)[0]["hrv_sdnn"]["trend"], "latest above your average")
        home, _ = card_with(days("hrv_sdnn", [40] + [50] * 29))
        self.assertEqual(brief_of(home)[0]["hrv_sdnn"]["trend"], "latest below your average")


class DateColumnTest(unittest.TestCase):
    """D166: Daily reads 30-day average · Date · Ideal; the date is the newest reading's day in that
    row, the latest value is in the brief only, and the footer is the import line alone."""

    def test_the_row_is_dated_by_its_newest_reading(self):
        _, card = card_with(days("resting_hr", [58] * 5)[3:])
        r = row(card, "resting_hr")
        self.assertEqual(r["date"], "Oct 27")
        self.assertNotIn("latest", r)
        self.assertEqual(r["mean30"], "58 bpm")

    def test_blood_pressure_takes_the_newer_of_its_two(self):
        entries = days("bp_systolic", [118] * 3)[2:] + days("bp_diastolic", [76] * 3)
        home, card = card_with(entries)
        self.assertEqual(row(card, "bp")["date"], "Oct 30")
        self.assertNotIn("latest", row(card, "bp"))
        _, b = brief_of(home)
        bp = next(w for w in b["wearables_30_days"] if w["id"] == "bp")
        self.assertEqual((bp["latest"], bp["date"]), ("118/76 mmHg", "2026-10-30"))

    def test_the_brief_keeps_the_latest_value_and_its_date(self):
        home, card = card_with(days("resting_hr", [52] + [60] * 9) + days("steps", [9000] * 3)[1:])
        _, b = brief_of(home)
        w = {r["id"]: r for r in b["wearables_30_days"]}
        self.assertEqual((w["resting_hr"]["latest"], w["resting_hr"]["date"]), ("52 bpm", "2026-10-30"))
        self.assertEqual(w["resting_hr"]["mean_30_days"], "59 bpm")
        self.assertEqual((w["steps"]["latest"], w["steps"]["date"]), ("9,000 steps", "2026-10-29"))
        self.assertEqual(row(card, "steps")["date"], "Oct 29")

    def test_no_footer_every_row_carries_its_date(self):
        """D165's "Latest typed reading …" is gone, and D173 drops the import line: every row
        carries its own date and Records lists imports."""
        typed = helpers.entry(
            "bp_systolic",
            128,
            d(0),
            "document",
            unit="mmHg",
            doc={"sha256": "t", "name": "Typed note \u00b7 Oct 30, 2026"},
        )
        typed_d = helpers.entry(
            "bp_diastolic",
            82,
            d(0),
            "document",
            unit="mmHg",
            doc={"sha256": "t", "name": "Typed note \u00b7 Oct 30, 2026"},
        )
        _, card = card_with(days("resting_hr", [58] * 5)[1:] + [typed, typed_d])
        self.assertNotIn("sources", card["health"])
        self.assertEqual((row(card, "bp")["date"], row(card, "resting_hr")["date"]), ("Oct 30", "Oct 29"))
        doc = helpers.entry("resting_hr", 61, d(0), "document", unit="bpm", doc={"sha256": "v", "name": "visit.pdf"})
        _, card = card_with([doc])
        self.assertNotIn("sources", card["health"])
        self.assertEqual(row(card, "resting_hr")["date"], "Oct 30")


class HealthViewTest(unittest.TestCase):
    def test_the_ideal_column_and_its_mark(self):
        """Round 20: a met ideal is marked "✓", not painted in the accent, which is this window's link color;
        Body's "at ideal" says it in words."""
        with open(os.path.join(helpers.REPO, "qml", "views", "Health.qml"), encoding="utf-8") as f:
            qml = f.read()
        self.assertIn('comparison: "Ideal"', qml)
        self.assertIn('text: daily.modelData.ideal + (daily.modelData.met === true ? " ✓" : "")', qml)
        self.assertNotIn("Commons.Color.accent", qml)
        with open(os.path.join(helpers.REPO, "qml", "views", "Body.qml"), encoding="utf-8") as f:
            body = f.read()
        self.assertNotIn("at_ideal ? Commons.Color.accent", body, "Body's at-ideal styling")

    def test_short_ideal_texts(self):
        entries = []
        for m, v in (("resting_hr", 58), ("hrv_sdnn", 50), ("sleep_total", 450), ("steps", 9000)):
            entries += days(m, [v] * 30)
        entries += days("bp_systolic", [118] * 30) + days("bp_diastolic", [76] * 30)
        _, card = card_with(entries)
        got = {r["id"]: r["ideal"] for r in card["health"]["daily"]}
        self.assertEqual(
            got,
            {
                "resting_hr": "≤ 60 bpm",
                "hrv_sdnn": "Your own trend",
                "sleep_total": "7–9 h",
                "steps": "≥ 8,000",
                "bp": "< 120/80 mmHg",
            },
        )

    def test_the_doctor_line_and_the_flag_show(self):
        _, card = card_with(days("resting_hr", [29] * 30) + days("sleep_total", [560] * 30))
        self.assertIn(
            "Your 30-day average resting heart rate is 30 bpm or less. Consider checking with your doctor.",
            card["health"]["notes"],
        )
        self.assertEqual(
            card["health"]["daily_flags"],
            ["Your sleep averages 9 h or more, outside the 7–9 h ideal. Don't cut sleep to reach it."],
        )


class BriefTest(unittest.TestCase):
    def test_every_daily_metric_is_carried(self):
        home, _ = card_with(days("resting_hr", [58] * 30) + days("sleep_total", [450] * 30))
        ideals, b = brief_of(home)
        self.assertEqual(b["format"], 8)
        self.assertEqual(list(ideals), list(DAILY))
        for r in ideals.values():
            for key in ("ideal", "direction", "threshold", "mean_30_days", "met", "soft_flag", "doctor", "note"):
                self.assertIn(key, r)
        rhr = ideals["resting_hr"]
        self.assertEqual(
            (rhr["direction"], rhr["threshold"], rhr["mean_30_days"], rhr["met"]),
            ("at_most", {"value": 60, "unit": "bpm"}, "58 bpm", True),
        )
        self.assertEqual(ideals["sleep_total"]["threshold"], {"low": 7.0, "high": 9.0, "unit": "h"})
        self.assertEqual(ideals["steps"]["direction"], "at_least")
        self.assertEqual(ideals["bp_systolic"]["direction"], "below")
        self.assertEqual(ideals["sleep_total"]["direction"], "range")
        self.assertEqual((ideals["hrv_sdnn"]["direction"], ideals["hrv_sdnn"]["threshold"]), ("own_trend", None))
        self.assertEqual((ideals["steps"]["mean_30_days"], ideals["steps"]["met"]), (None, None))

    def test_steps_say_steps_in_the_brief(self):
        """D165: a plan's "9,000 steps" traces to the brief's steps, by their unit."""
        home, card = card_with(days("steps", [9000] * 30))
        ideals, b = brief_of(home)
        self.assertEqual(ideals["steps"]["mean_30_days"], "9,000 steps")
        self.assertEqual(ideals["steps"]["threshold"], {"value": 8000, "unit": "steps"})
        wear = next(r for r in b["wearables_30_days"] if r["id"] == "steps")
        self.assertEqual((wear["latest"], wear["mean_30_days"]), ("9,000 steps", "9,000 steps"))
        self.assertEqual(row(card, "steps")["mean30"], "9,000", "Health shows the bare count")

    def test_the_doctor_line_is_not_a_stop_flag(self):
        import test_coach

        home = test_coach.coach_home()
        with open(os.path.join(home, "index.jsonl"), "a", encoding="utf-8") as f:
            f.writelines(json.dumps(e, sort_keys=True) + "\n" for e in days("resting_hr", [28] * 30))
        test_coach.save_profile(home)
        out, code = helpers.run(home, "coach")
        self.assertEqual(code, 0, out)
        with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
            b = json.load(f)
        self.assertEqual(b["stop_flags"], [])
        self.assertTrue(next(r for r in b["daily_ideals"] if r["id"] == "resting_hr")["doctor"])

    def test_plan_check_traces_the_ideals_numbers(self):
        import test_coach

        home, b = test_coach.ready_home()
        for habit, ok in (
            ("Walk to at least 8,000 steps a day", True),
            ("Sleep 7 hours or more", True),
            ("Walk to 10,000 steps a day", False),
            ("Keep your resting heart rate under 53 bpm", False),
        ):
            with self.subTest(habit=habit):
                out, code = test_coach.check(home, test_coach.valid_plan(b, habits=[habit]))
                self.assertEqual(code == 0, ok, out)


class DefinitionsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from vitruvian import reference

        cls.src = reference.sources()["metrics"]
        _, card = card_with([])
        cls.rows = {r["id"]: r for g in card["reference"]["groups"] for r in g["rows"]}

    def test_every_daily_metric_has_two_sources_one_current(self):
        for mid in DAILY:
            cites = self.src[mid]["citations"]
            with self.subTest(metric=mid):
                self.assertGreaterEqual(len(cites), 2)
                self.assertTrue(any(c["year"] >= 2016 for c in cites))
                for c in cites:
                    self.assertTrue(c["cite"].endswith("PMID " + c["pmid"]), c["cite"])
                    self.assertIn(str(c["year"]), c["cite"])

    def test_the_entries(self):
        rhr = self.rows["resting_hr"]
        self.assertEqual(rhr["line"], "Resting heart rate · ideal ≤ 60 bpm ›")
        self.assertEqual(rhr["ideal"], "≤ 60 bpm, judged on your 30-day average")
        self.assertEqual(rhr["direction"], "At most: any value at or under it is at your ideal.")
        self.assertNotIn("for_the_plan", rhr)
        self.assertIn("Zhang D et al. CMAJ 2016;188:E53–E63. PMID 26598376", rhr["evidence"])
        self.assertEqual(self.rows["sleep_total"]["direction"], "A range: 7 h or more and under 9 h is at your ideal.")
        self.assertEqual(self.rows["steps"]["line"], "Steps · ideal ≥ 8,000 ›")
        self.assertEqual(self.rows["hrv_rmssd"]["line"], "HRV (RMSSD) · your own trend ›")
        self.assertIn("not a diagnosis", self.rows["steps"]["source"])
        for mid in DAILY:
            self.assertTrue(self.rows[mid]["direction"] and self.rows[mid]["evidence"], mid)
            self.assertLess(len(self.rows[mid]["line"]), 60, mid)
        with open(os.path.join(helpers.REPO, "qml", "views", "Reference.qml"), encoding="utf-8") as f:
            self.assertIn("metric.modelData.direction", f.read())

    def test_the_readme_has_every_citation(self):
        with open(os.path.join(helpers.REPO, "README.md"), encoding="utf-8") as f:
            readme = f.read()
        for mid in DAILY:
            for c in self.src[mid]["citations"]:
                self.assertIn(c["cite"], readme, mid)


class EachDayOnceTest(unittest.TestCase):
    """B19: two sources on one day don't average into a value neither of them read (amends D37)."""

    def mean_of(self, entries, rid="steps"):
        return row(card_with(entries)[1], rid)

    def test_the_same_day_winner_stands_for_its_day(self):
        """A daily value is the device's: a native import beats a document that day (round 26, D248)."""
        readings = [(d(1), 0.5, 5000), (d(1), 1, 9000)]
        entries = [steps_from("document", 5000, d(1)), steps_from("apple_health", 9000, d(1), key="s|1|w")]
        r = self.mean_of(entries)
        self.assertEqual(r["mean30"], "9,000")
        self.assertEqual(oracle.mean_each_day_once(readings), 9000)
        self.assertTrue(r["met"], "two sources averaged to 7,000 would miss the ideal")

    def test_a_hand_entry_beats_a_document(self):
        entries = [steps_from("document", 5000, d(1)), steps_from("checkin", 9000, d(1))]
        self.assertEqual(self.mean_of(entries)["mean30"], "9,000")

    def test_every_other_day_still_counts(self):
        entries = [
            steps_from("document", 5000, d(1)),
            steps_from("apple_health", 9000, d(1), key="s|1|w"),
            steps_from("apple_health", 8000, d(2), key="s|2|w"),
        ]
        readings = [(d(1), 0.5, 5000), (d(1), 1, 9000), (d(2), 1, 8000)]
        self.assertEqual(oracle.mean_each_day_once(readings), 8500)
        self.assertEqual(self.mean_of(entries)["mean30"], "8,500")

    def test_blood_pressure_keeps_every_reading(self):
        entries = [
            helpers.entry("bp_systolic", 110, d(1), "document", unit="mmHg"),
            helpers.entry("bp_systolic", 130, d(1), "apple_health", unit="mmHg", key="b|1|c"),
            helpers.entry("bp_diastolic", 70, d(1), "document", unit="mmHg"),
            helpers.entry("bp_diastolic", 90, d(1), "apple_health", unit="mmHg", key="d|1|c"),
        ]
        self.assertEqual(self.mean_of(entries, "bp")["mean30"], "120/80 mmHg")

    def test_the_count_behind_a_verdict_counts_days(self):
        home = helpers.new_home()
        entries = [steps_from("document", 9000, d(1)), steps_from("apple_health", 5000, d(1), key="s|1|w")]
        helpers.write_index(home, scenarios.height_only() + entries)
        helpers.run(home, "plan-brief")
        with open(os.path.join(home, "plan-brief.json"), encoding="utf-8") as f:
            ideals = {r["id"]: r for r in json.load(f)["daily_ideals"]}
        self.assertEqual(ideals["steps"]["readings_30_days"], 1)

    def test_hrv_keeps_its_own_devices_days(self):
        """The latest device's reading stands even on a day another device would have won."""
        ring = days("hrv_sdnn", [90, 80], device="Ring")
        typed = helpers.entry("hrv_sdnn", 20, d(1), "document", unit="ms")
        r = self.mean_of(ring + [typed], "hrv_sdnn")
        self.assertEqual(r["mean30"], "85 ms")


if __name__ == "__main__":
    unittest.main()
