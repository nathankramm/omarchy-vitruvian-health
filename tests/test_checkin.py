"""Check-in rules (§6.5) through checkin-save and log-weight."""

import json
import unittest

import helpers
import scenarios

# dates after the pinned today are computed, never typed
LATER_3 = scenarios.d(-3)
LATER_14 = scenarios.d(-14)


def save(home, values, **more):
    payload = {"values": values}
    payload.update(more)
    if "confirm" in more:
        payload["confirm"] = helpers.answers(values, more["confirm"], more.get("date", "2026-10-30"))
    return helpers.run(home, "checkin-save", json.dumps(payload))[0]


def with_height():
    home = helpers.new_home()
    helpers.write_index(home, scenarios.height_only())
    return home


def stored(home, metric):
    from vitruvian import store

    entries, _ = store.Store(home).read_index()
    return [e for e in entries if e["metric"] == metric]


class ReadingsTest(unittest.TestCase):
    def test_two_that_agree_store_their_mean(self):
        home = with_height()
        out = save(home, {"waist": {"readings": ["100.0", "100.8"], "unit": "cm"}})
        self.assertTrue(out["ok"])
        self.assertAlmostEqual(stored(home, "waist")[0]["value"], 100.4)

    def test_two_that_differ_ask_for_a_third(self):
        home = with_height()
        out = save(home, {"waist": {"readings": ["100.0", "101.3"], "unit": "cm"}})
        self.assertEqual(out["results"]["waist"]["status"], "needs_third")
        self.assertEqual(stored(home, "waist"), [])

    def test_three_store_the_median(self):
        home = with_height()
        save(home, {"waist": {"readings": ["100.0", "101.3", "100.4"], "unit": "cm"}})
        self.assertAlmostEqual(stored(home, "waist")[0]["value"], 100.4)

    def test_floor_of_5_mm(self):
        """Wrist allows 3 mm, floored to 5: 4 mm apart still agree, 6 mm do not."""
        out = save(with_height(), {"wrist": {"readings": ["17.0", "17.4"], "unit": "cm"}})
        self.assertEqual(out["results"]["wrist"]["status"], "ok")
        out = save(with_height(), {"wrist": {"readings": ["17.0", "17.6"], "unit": "cm"}})
        self.assertEqual(out["results"]["wrist"]["status"], "needs_third")

    def test_calf_keeps_the_highest(self):
        home = with_height()
        save(home, {"calf": {"readings": ["38.0", "39.5", "38.8"], "unit": "cm"}})
        self.assertAlmostEqual(stored(home, "calf")[0]["value"], 39.5)

    def test_one_reading_stores_itself_and_keeps_the_original(self):
        home = with_height()
        save(home, {"neck": {"readings": ["15.5"], "unit": "in"}})
        e = stored(home, "neck")[0]
        self.assertAlmostEqual(e["value"], 39.37)
        self.assertEqual(e["unit"], "cm")
        self.assertEqual(e["orig"], {"value": "15.5", "unit": "in", "readings": ["15.5"]})
        self.assertEqual(e["source"], "checkin")


class RefusalsTest(unittest.TestCase):
    def test_out_of_bounds_is_refused_with_the_reason(self):
        out = save(with_height(), {"waist": {"readings": ["36"], "unit": "cm"}})
        self.assertEqual(out["results"]["waist"]["status"], "refused")
        self.assertIn("Outside", out["results"]["waist"]["reason"])

    def test_tape_needs_a_height(self):
        out = save(helpers.new_home(), {"waist": {"readings": ["90"], "unit": "cm"}})
        self.assertEqual(out["results"]["waist"]["reason"], "Add your height in Your details first.")

    def test_unit_not_accepted(self):
        out = save(with_height(), {"waist": {"readings": ["90"], "unit": "furlong"}})
        self.assertEqual(out["results"]["waist"]["status"], "refused")

    def test_labs_are_not_check_in_values(self):
        out = save(with_height(), {"ldl_c": {"readings": ["100"], "unit": "mg/dL"}})
        self.assertEqual(out["results"]["ldl_c"]["status"], "refused")

    def test_not_a_number(self):
        out = save(with_height(), {"neck": {"readings": ["abc"], "unit": "cm"}})
        self.assertEqual(out["results"]["neck"]["status"], "refused")

    def test_future_date(self):
        payload = {"date": LATER_3, "values": {"neck": {"readings": ["40"], "unit": "cm"}}}
        out, code = helpers.run(with_height(), "checkin-save", json.dumps(payload))
        self.assertEqual(code, 1)
        self.assertIn("future", out["error"])


class DoubleCheckTest(unittest.TestCase):
    def test_more_than_5_percent_from_a_recent_value_asks(self):
        home = with_height()
        save(home, {"waist": {"readings": ["100"], "unit": "cm"}}, date=scenarios.d(10))
        out = save(home, {"waist": {"readings": ["106"], "unit": "cm"}})
        self.assertEqual(out["results"]["waist"]["status"], "confirm")
        self.assertIn("Last reading was", out["results"]["waist"]["reason"])
        out = save(home, {"waist": {"readings": ["106"], "unit": "cm"}}, confirm=["waist"])
        self.assertEqual(out["results"]["waist"]["status"], "ok")

    def test_old_values_do_not_ask(self):
        """A site's reading over 30 days old asks nothing; the weight and the waist are held at any age (round 38, A-7;
        round 40, A-4)."""
        home = with_height()
        save(home, {"neck": {"readings": ["38"], "unit": "cm"}}, date=scenarios.d(35))
        out = save(home, {"neck": {"readings": ["40.5"], "unit": "cm"}})
        self.assertEqual(out["results"]["neck"]["status"], "ok")

    def test_dry_run_writes_nothing(self):
        home = with_height()
        out = save(home, {"waist": {"readings": ["100"], "unit": "cm"}}, dry_run=True)
        self.assertEqual(out["results"]["waist"]["status"], "ok")
        self.assertEqual(stored(home, "waist"), [])


class ZeroScoreTest(unittest.TestCase):
    def test_a_retest_after_a_score_of_zero(self):
        """0 is a valid score and has no ratio: the retest saves, it never divides by it (R7)."""
        home = with_height()
        first = {"sit_to_stand": {"readings": ["0"], "unit": "score"}}
        self.assertTrue(save(home, first, date=scenarios.d(3))["ok"])
        out = save(home, {"sit_to_stand": {"readings": ["4"], "unit": "score"}})
        self.assertTrue(out["ok"], out)
        self.assertEqual([e["value"] for e in stored(home, "sit_to_stand")], [0.0, 4.0])


class QuickWeightTest(unittest.TestCase):
    def test_shows_the_7_day_average(self):
        home = with_height()
        for days_ago, kg in ((2, "90"), (1, "91")):
            helpers.run(home, "log-weight", kg, "kg", today=scenarios.d(days_ago))
        out, _ = helpers.run(home, "--units", "metric", "log-weight", "92", "kg")
        self.assertEqual(out["text"], "7-day average 91.0 kg")
        self.assertEqual(stored(home, "weight")[-1]["source"], "quick")

    def test_us_default_unit_and_latest(self):
        out, _ = helpers.run(with_height(), "log-weight", "200")
        self.assertEqual(out["text"], "Latest 200.0 lb")

    def test_big_jump_asks(self):
        home = with_height()
        helpers.run(home, "log-weight", "200", today=scenarios.d(1))
        out, _ = helpers.run(home, "log-weight", "220")
        self.assertEqual(out["status"], "confirm")
        out, _ = helpers.run(home, "log-weight", "220", "--confirm")
        self.assertEqual(out["status"], "ok")


class DueTest(unittest.TestCase):
    def test_the_last_tests_are_the_newest(self):
        """Nothing paints this date any more (D180), but a next date counts from it."""
        from vitruvian import checkin
        from vitruvian.record import Record

        tests = [
            helpers.entry("pushups", 30.0, scenarios.d(40), source="checkin", unit="count"),
            helpers.entry("sit_to_stand", 8.0, scenarios.d(10), source="checkin", unit="score"),
        ]
        due = checkin.fitness_due(Record(scenarios.height_only() + tests, scenarios.TODAY), scenarios.TODAY)
        self.assertEqual(due["last"], str(scenarios.d(10))[:10])

    def test_due_every_14_days(self):
        home = with_height()
        card, _ = helpers.run(home, "card")
        self.assertTrue(card["bar"]["attention"])
        self.assertEqual(card["quick"]["status"], "Measure your waist to start")
        save(home, {"waist": {"readings": ["100"], "unit": "cm"}})
        card, _ = helpers.run(home, "card")
        self.assertFalse(card["bar"]["attention"])
        self.assertEqual(card["body"]["tape_status"]["text"], "Last check-in Oct 30 \u00b7 Due Nov 13")
        card, _ = helpers.run(home, "card", today=LATER_14)
        self.assertTrue(card["bar"]["attention"])

    def test_once_sites_drop_out_after_measuring(self):
        home = with_height()
        card, _ = helpers.run(home, "card")
        wrist = [s for s in card["checkin"]["sites"] if s["id"] == "wrist"][0]
        self.assertTrue(wrist["included"])
        save(home, {"wrist": {"readings": ["17"], "unit": "cm"}})
        card, _ = helpers.run(home, "card")
        wrist = [s for s in card["checkin"]["sites"] if s["id"] == "wrist"][0]
        self.assertFalse(wrist["included"])


if __name__ == "__main__":
    unittest.main()
