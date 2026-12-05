"""Round 57, R54-3: the brief's rules no test failed on when they were gone. A man under a waist priority whose fat to
lose reads "none" is given his energy range, never a cut (D184); and a new height moves what a plan rests on, so the
Plan tab says "Your numbers changed". Every value is synthetic."""

import datetime as dt
import json
import os
import unittest

import helpers
import scenarios
import test_coach
from vitruvian import brief, card, store, views_plan

ACCEPTED = dt.date(2026, 10, 30)
LATER = dt.date(2026, 11, 4)


def view(home, day):
    now = dt.datetime.combine(day, dt.time(12, 0)).astimezone()
    return card.View(store.Store(home), dict(os.environ), "us", day, now)


class NoFatToLoseTest(unittest.TestCase):
    def test_a_waist_priority_with_no_fat_to_lose_is_given_the_energy_range(self):
        """170 cm, 100 kg at 13.51% measured: a waist far over its ideal, so the waist leads, and a few grams over his
        13.5%, so the weight is over its ideal (no hold) while the fat to lose rounds to "none"."""
        home = helpers.new_home()
        helpers.write_index(
            home,
            [
                helpers.entry("height", 170, "2026-10-01", unit="cm"),
                helpers.entry("weight", 100, "2026-10-20", unit="kg"),
                helpers.entry("waist", 100, "2026-10-20", unit="cm"),
                helpers.entry("body_fat_pct", 13.51, "2026-10-20", source="checkin", unit="%"),
            ],
        )
        b = test_coach.save_profile(home)
        self.assertEqual((b["priority"], b["hold"], b["gaps"]["fat_to_lose"]), ("waist", "", "none"))
        intake, energy = b["nutrition"]["intake_kcal_per_day"], b["nutrition"]["energy_kcal_per_day"]
        self.assertEqual((intake["low"], intake["high"]), (energy["low"], energy["high"]))
        self.assertEqual(intake["basis"], "your daily energy estimate")


class HeightTest(unittest.TestCase):
    def test_a_new_height_moves_the_plans_fingerprint(self):
        home = helpers.new_home()
        helpers.write_index(home, scenarios.mockup())
        plan = {
            "index_id": brief.index_id(view(home, ACCEPTED)),
            "accepted_at": "2026-10-30T12:00:00-05:00",
            "gates": brief.gates(view(home, ACCEPTED)),
        }
        before = brief.priority(view(home, LATER))
        taller = helpers.entry("height", 188.5, "2026-11-03", source="checkin", unit="cm")
        taller["recorded"] = "2026-11-03T08:00:00-06:00"
        with open(os.path.join(home, "index.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(taller) + "\n")
        # nothing else a plan rests on moved: only the height
        self.assertEqual(brief.priority(view(home, LATER)), before)
        self.assertNotEqual(brief.index_id(view(home, LATER)), plan["index_id"])
        self.assertTrue(views_plan.numbers_changed(view(home, LATER), plan))


if __name__ == "__main__":
    unittest.main()
