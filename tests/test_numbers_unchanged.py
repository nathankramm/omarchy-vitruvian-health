"""A plan is never flagged by days passing alone (round 30, G-6). The weight a plan rests on is the 7-day average
while three days in the window have one, else the latest: as days pass with nothing entered, the window empties, the
figure flips from the average to the latest, the cut can end with it, and the tab said "Your numbers changed" though
nothing had. With nothing saved or removed since the plan was accepted, only a birthday flags it (round 65, plan_flags);
a value saved since that ends the cut says so at once."""

import datetime as dt
import json
import os
import unittest

import helpers
import scenarios
from vitruvian import brief, card, plan_flags, store

ACCEPTED = dt.date(2026, 10, 30)
LATER = dt.date(2026, 11, 4)


def view(home, day):
    now = dt.datetime.combine(day, dt.time(12, 0)).astimezone()
    return card.View(store.Store(home), dict(os.environ), "us", day, now)


def weights():
    """95.5 kg on Oct 28 and 29, 93 kg on Oct 30: a 7-day average over his 93.8 kg ideal on Oct 30, the latest under it
    on Nov 4, when only two days are left in the window; never 5% down, so no doctor line comes with it."""
    days = (("2026-10-28", 95.5), ("2026-10-29", 95.5), ("2026-10-30", 93.0))
    return [helpers.entry("weight", kg, day, source="quick", unit="kg") for day, kg in days]


class DaysPassingTest(unittest.TestCase):
    def setUp(self):
        self.home = helpers.new_home()
        mine = [e for e in scenarios.mockup() if e["metric"] != "weight"]
        helpers.write_index(self.home, mine + weights())
        self.plan = {
            "accepted_at": "2026-10-30T12:00:00-05:00",
            "start_date": ACCEPTED.isoformat(),
            "gates": brief.gates(view(self.home, ACCEPTED)),
            "focus": ["waist"],
        }

    def test_the_cut_ends_with_the_days(self):
        self.assertTrue(brief.cuts(view(self.home, ACCEPTED)))
        self.assertFalse(brief.cuts(view(self.home, LATER)))

    def test_nothing_entered_says_nothing(self):
        self.assertEqual(plan_flags.flag(view(self.home, LATER), self.plan), "")

    def test_a_value_saved_since_says_so(self):
        e = helpers.entry("weight", 91.5, "2026-11-03", source="quick", unit="kg")
        e["recorded"] = "2026-11-03T08:00:00-06:00"
        with open(os.path.join(self.home, "index.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(e) + "\n")
        said = plan_flags.flag(view(self.home, LATER), self.plan)
        self.assertEqual(said, "Your weight is at or under its ideal now: this plan still has a cut")

    def test_a_plan_with_no_time_to_go_by_is_held_by_its_check_alone(self):
        plan = {k: v for k, v in self.plan.items() if k != "accepted_at"}
        self.assertEqual(plan_flags.flag(view(self.home, LATER), plan), "")


if __name__ == "__main__":
    unittest.main()
