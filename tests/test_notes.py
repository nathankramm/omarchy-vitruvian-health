"""Health notes and the one stop (§6.9, §13.1 notes)."""

import datetime as dt
import unittest

import helpers
import oracle_vitruvian as oracle
import scenarios
from scenarios import TODAY, d
from vitruvian import notes
from vitruvian.record import Record


def bp(days_ago, s, dia, hour=7):
    stamp = f"{d(days_ago)}T{hour:02d}:00:00-05:00"
    return [
        helpers.entry("bp_systolic", float(s), stamp, "apple_health", "mmHg"),
        helpers.entry("bp_diastolic", float(dia), stamp, "apple_health", "mmHg"),
    ]


def card_for(entries):
    home = helpers.new_home()
    helpers.write_index(home, entries)
    return helpers.run(home, "card")[0]


class BloodPressureTest(unittest.TestCase):
    def test_132_84_over_14_days_gives_the_note(self):
        e = scenarios.height_only() + bp(1, 130, 84) + bp(4, 134, 85) + bp(8, 131, 83) + bp(12, 133, 84)
        card = card_for(e)
        self.assertEqual(card["health"]["notes"], [notes.BP_NOTE])

    def test_three_readings_are_not_enough(self):
        e = scenarios.height_only() + bp(1, 140, 90) + bp(4, 140, 90) + bp(8, 140, 90)
        self.assertEqual(card_for(e)["health"]["notes"], [])

    def test_older_readings_do_not_count(self):
        e = scenarios.height_only() + bp(1, 140, 90) + bp(4, 140, 90) + bp(8, 140, 90) + bp(14, 140, 90)
        self.assertEqual(card_for(e)["health"]["notes"], [])

    def test_182_95_stops_coach_with_the_reading(self):
        record = Record(scenarios.height_only() + bp(2, 182, 95), TODAY)
        text = notes.bp_stop(record, TODAY, "us")
        self.assertEqual(
            text,
            "Blood pressure 182/95 mmHg on Oct 28. Seek medical care now."
            " If the reading is wrong, remove it in Records.",
        )

    def test_a_high_reading_sharing_a_timestamp_still_stops(self):
        """D67: two readings at the same second (a cuff and an app) must not hide the high one."""
        stamp = d(2) + "T07:30:00-05:00"
        same = [
            helpers.entry("bp_systolic", 182.0, stamp, "apple_health", "mmHg", recorded=d(2) + "T07:30:00-05:00"),
            helpers.entry("bp_diastolic", 95.0, stamp, "apple_health", "mmHg", recorded=d(2) + "T07:30:00-05:00"),
            helpers.entry("bp_systolic", 124.0, stamp, "apple_health", "mmHg", recorded=d(2) + "T08:00:00-05:00"),
            helpers.entry("bp_diastolic", 79.0, stamp, "apple_health", "mmHg", recorded=d(2) + "T08:00:00-05:00"),
        ]
        text = notes.bp_stop(Record(scenarios.height_only() + same, TODAY), TODAY, "us")
        self.assertIsNotNone(text)
        self.assertIn("182/95 mmHg", text)

    def test_180_120_exactly_does_not_stop(self):
        record = Record(scenarios.height_only() + bp(2, 180, 120), TODAY)
        self.assertIsNone(notes.bp_stop(record, TODAY, "us"))

    def test_a_stop_reading_8_days_old_still_stops(self):
        """Round 25 (review #3): the stop holds however old; since round 29 until a 7-day average follows it."""
        record = Record(scenarios.height_only() + bp(7, 190, 100), TODAY)
        self.assertIsNotNone(notes.bp_stop(record, TODAY, "us"))

    def test_one_lower_reading_after_it_keeps_the_stop(self):
        """Round 29 (review #11): one lower reading lifted it in round 25."""
        record = Record(scenarios.height_only() + bp(7, 190, 100) + bp(2, 132, 84), TODAY)
        self.assertIsNotNone(notes.bp_stop(record, TODAY, "us"))

    def test_a_week_of_lower_readings_on_three_days_clears_the_stop(self):
        record = Record(
            scenarios.height_only() + bp(9, 190, 100) + bp(6, 132, 84) + bp(4, 130, 82) + bp(2, 128, 80), TODAY
        )
        self.assertIsNone(notes.bp_stop(record, TODAY, "us"))

    def test_engine_agrees_with_the_oracle(self):
        cases = [
            [(1, 129, 79), (2, 131, 79), (3, 130, 79), (4, 130, 79)],
            [(1, 120, 80), (2, 120, 80), (3, 120, 80), (5, 120, 80)],
            [(1, 120, 79), (2, 120, 79), (3, 120, 79), (13, 120, 85)],
            [(0, 181, 70)],
            [(6, 150, 121)],
            [(1, 125, 78), (9, 140, 85), (10, 135, 82), (11, 128, 79)],
            [(2, 180, 120)],
            [(7, 190, 100)],
            [(40, 185, 122)],
            [(40, 185, 122), (3, 140, 90)],
            [(9, 130, 80), (4, 181, 90)],
            [(1, 130, 70), (2, 130, 70), (3, 130, 70), (14, 150, 70)],
            [(1, 120, 80), (2, 120, 80), (3, 120, 80)],
            # round 29: a week on 3 days lifts a line, one lower reading never does
            [(10, 185, 122), (8, 140, 90), (5, 138, 88), (3, 136, 86)],
            [(10, 185, 122), (9, 140, 90), (8, 138, 88), (5, 136, 86)],
            [(8, 185, 122), (7, 140, 90), (1, 136, 86)],
            [(7, 185, 122), (6, 140, 90), (3, 138, 88), (0, 136, 86)],
            [(6, 185, 122), (5, 140, 90), (4, 138, 88), (0, 136, 86)],
            [(12, 185, 122), (10, 150, 95), (8, 148, 94), (5, 182, 110), (3, 140, 90)],
            [(2, 178, 118)],
            [(2, 160, 70)],
            [(2, 120, 100)],
            [(2, 159, 99)],
            [(9, 165, 102), (7, 140, 88), (4, 138, 86), (2, 136, 84)],
            [(9, 165, 102), (1, 140, 88)],
            [(9, 185, 122), (7, 165, 102), (4, 150, 95), (2, 140, 90)],
        ]
        for case in cases:
            with self.subTest(case=case):
                entries = scenarios.height_only()
                for days_ago, s, dia in case:
                    entries += bp(days_ago, s, dia)
                record = Record(entries, TODAY)
                readings = [(TODAY - dt.timedelta(days=n), s, dia) for n, s, dia in case]
                self.assertEqual(notes.bp_note(record, TODAY), oracle.bp_note(readings, TODAY))
                self.assertEqual(notes.bp_stop(record, TODAY, "us") is not None, oracle.bp_stop(readings, TODAY))
                self.assertEqual(notes.bp_high_note(record, TODAY, "us") is not None, oracle.bp_high(readings, TODAY))


class LabRangeTest(unittest.TestCase):
    def test_a_lab_outside_its_printed_range_gets_no_note(self):
        lab = helpers.entry(
            "ldl_c",
            190.0,
            d(5),
            "document",
            "mg/dL",
            lab_range="< 100",
            orig={"value": "190", "unit": "mg/dL", "label": "LDL"},
        )
        card = card_for(scenarios.height_only() + [lab])
        self.assertEqual(card["health"]["notes"], [])
        self.assertEqual(card["health"]["labs"][0]["lab_range"], "< 100")
        self.assertEqual(card["body"]["notes"], [])


class WeightLossTest(unittest.TestCase):
    def maintain_then(self, now_kg, bf):
        """6'2", 100 kg seven months ago, `now_kg` this week, body fat measured."""
        e = scenarios.height_only() + [helpers.entry("weight", 100.0, d(200))]
        e += scenarios.weights({0: now_kg, 1: now_kg, 2: now_kg})
        e += [helpers.entry("body_fat_pct", bf, d(3), "document")]
        return card_for(e)

    def test_6_percent_down_in_maintain_gives_the_note(self):
        card = self.maintain_then(94.0, 13.5)
        self.assertEqual(card["numbers"]["phase"], "maintain")
        self.assertEqual(card["body"]["notes"], [notes.WEIGHT_NOTE])

    def test_6_percent_down_with_fat_to_lose_gives_none_at_a_safe_pace(self):
        """Round 63: a 20% body fat is fat to lose, and no weigh-in 4 weeks back shows a fast pace, so it is a cut and
        the line stays away (round 28, review #10 showed it)."""
        card = self.maintain_then(94.0, 20.0)
        self.assertEqual(card["numbers"]["phase"], "cut")
        self.assertEqual(card["body"]["notes"], [])

    def test_6_percent_down_with_the_waist_over_gives_it_only_at_a_fast_pace(self):
        """Round 63: the waist over its ideal has fat to lose; 120 to 112 kg shows the line only when the last 4 weeks
        took off more than 1% a week (round 38, M12 showed it at any pace with no plan)."""
        e = scenarios.height_only() + [helpers.entry("weight", 120.0, d(200)), helpers.entry("waist", 110.0, d(1))]
        slow = e + scenarios.weights({28: 113.0, 0: 112.0, 1: 112.0, 2: 112.0})
        fast = e + scenarios.weights({28: 118.0, 0: 112.0, 1: 112.0, 2: 112.0})
        self.assertEqual(card_for(slow)["body"]["notes"], [])
        self.assertEqual(card_for(fast)["body"]["notes"], [notes.WEIGHT_NOTE])

    def test_the_reviews_case_gives_the_note(self):
        """180 cm, 80 kg down to 72 kg in 190 days: no waist, and a waist under its ideal, both show it."""
        e = [helpers.entry("height", 180.0, d(300), "onboarding"), helpers.entry("weight", 80.0, d(190))]
        e += scenarios.weights({0: 72.0, 1: 72.0, 2: 72.0})
        self.assertEqual(card_for(e)["body"]["notes"], [notes.WEIGHT_NOTE])
        self.assertEqual(card_for(e + [helpers.entry("waist", 78.0, d(1))])["body"]["notes"], [notes.WEIGHT_NOTE])

    def test_4_percent_down_in_maintain_gives_none(self):
        card = self.maintain_then(96.0, 13.5)
        self.assertEqual(card["body"]["notes"], [])


class WordingTest(unittest.TestCase):
    def test_only_the_fda_wording(self):
        for text in (notes.WEIGHT_NOTE, notes.BP_NOTE, notes.STOP):
            for word in ("abnormal", "hypertension", "disease", "diagnos"):
                self.assertNotIn(word, text.lower())


if __name__ == "__main__":
    unittest.main()
