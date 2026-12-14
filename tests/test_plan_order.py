"""The newest plan is the one accepted last in time, never the one whose stamp sorts last as text (round 23).

Live, 2026-11-11 08:13: a plan accepted at 08:13:45 lost to the sample's plan stamped 19:00 in another offset,
and the Plan tab kept the old plan with "Your setup changed"."""

import json
import os
import unittest

import helpers
from test_coach import MISSED_DAY, ready_home, valid_plan
from vitruvian import plan
from vitruvian.store import Store

BASE = {"format": plan.FORMAT, "brief_id": "x", "summary": "s", "sessions": []}


def plans_home(*plans):
    """plans/<name>.json for each (name, accepted_at or None, start_date, summary)."""
    home = helpers.new_home()
    os.makedirs(os.path.join(home, "plans"), mode=0o700)
    for name, stamp, start, summary in plans:
        p = {**BASE, "start_date": start, "summary": summary}
        if stamp is not None:
            p["accepted_at"] = stamp
        with open(os.path.join(home, "plans", name + ".json"), "w", encoding="utf-8") as f:
            json.dump(p, f)
    return Store(home)


def summaries(store):
    return [p["summary"] for p in plan.accepted_plans(store)]


class OrderTest(unittest.TestCase):
    def test_an_earlier_offset_that_sorts_later_as_text_is_older(self):
        # 09:00 at -05:00 is 14:00 UTC; 08:30 at -06:00 is 14:30 UTC: the second came last
        store = plans_home(
            ("2026-11-10", "2026-11-10T09:00:00-05:00", "2026-11-10", "first"),
            ("2026-11-10-2", "2026-11-10T08:30:00-06:00", "2026-11-10", "second"),
        )
        self.assertEqual(summaries(store), ["first", "second"])
        self.assertEqual(plan.current(store)["summary"], "second")

    def test_across_the_fall_back_change(self):
        # 2026-11-01 in Chicago: 01:30 CDT (06:30 UTC) comes before 01:10 CST (07:10 UTC)
        store = plans_home(
            ("2026-11-01", "2026-11-01T01:30:00-05:00", "2026-11-01", "daylight"),
            ("2026-11-01-2", "2026-11-01T01:10:00-06:00", "2026-11-01", "standard"),
        )
        self.assertEqual(plan.current(store)["summary"], "standard")

    def test_a_later_start_date_in_an_eastern_offset_can_be_older(self):
        # accepted at 23:30 UTC on the 8th in Paris (its date the 9th), then 01:00 UTC on the 9th in New York
        # (its date still the 8th): the one from New York is the newer
        store = plans_home(
            ("2026-11-09", "2026-11-09T00:30:00+01:00", "2026-11-09", "paris"),
            ("2026-11-08", "2026-11-08T20:00:00-05:00", "2026-11-08", "new york"),
        )
        self.assertEqual(plan.current(store)["summary"], "new york")

    def test_a_tie_keeps_the_files_order(self):
        store = plans_home(
            ("2026-11-10", "2026-11-10T12:00:00-06:00", "2026-11-10", "first"),
            ("2026-11-10-2", "2026-11-10T12:00:00-06:00", "2026-11-10", "second"),
            ("2026-11-10-10", "2026-11-10T12:00:00-06:00", "2026-11-10", "tenth"),
            ("2026-11-10-3", "2026-11-10T12:00:00-06:00", "2026-11-10", "third"),
        )
        self.assertEqual(summaries(store), ["first", "second", "third", "tenth"])

    def test_a_plan_without_a_stamp_keeps_its_files_place(self):
        # 23:30 read as UTC would come after Tokyo's 08:00 on the 10th (23:00 UTC on the 9th)
        store = plans_home(
            ("2026-11-08", "2026-11-08T08:00:00-06:00", "2026-11-08", "eighth"),
            ("2026-11-09", None, "2026-11-09", "ninth, unstamped"),
            ("2026-11-09-2", "2026-11-09T23:30:00", "2026-11-09", "ninth, no offset"),
            ("2026-11-10", "2026-11-10T08:00:00+09:00", "2026-11-10", "tenth"),
        )
        self.assertEqual(summaries(store), ["eighth", "ninth, unstamped", "ninth, no offset", "tenth"])

    def test_an_unreadable_stamp_keeps_its_files_place(self):
        store = plans_home(
            ("2026-11-09", "2026-11-09T08:00:00-06:00", "2026-11-09", "ninth"),
            ("2026-11-10", "not a time", "2026-11-10", "tenth"),
        )
        self.assertEqual(plan.current(store)["summary"], "tenth")


class AcceptedTest(unittest.TestCase):
    """Through plan-check: each plan accepted on one day shows at once, whatever its neighbor's offset."""

    def accept(self, home, brief, stamp, habit):
        with open(os.path.join(home, "plan.json"), "w", encoding="utf-8") as f:
            json.dump(valid_plan(brief, habits=[habit]), f)
        out, code = helpers.run(home, "plan-check", env={"VITRUVIAN_NOW": stamp})
        self.assertEqual(code, 0, out)
        card, _ = helpers.run(home, "card")
        # the habit, without the missed day's line beside it (round 71)
        return [h for h in card["plan"]["habits"] if h != MISSED_DAY]

    def test_a_second_and_a_third_plan_on_one_day_show(self):
        home, b = ready_home()
        self.assertEqual(self.accept(home, b, "2026-10-30T09:00:00-05:00", "Walk after dinner"), ["Walk after dinner"])
        self.assertEqual(self.accept(home, b, "2026-10-30T09:20:00-05:00", "Walk after lunch"), ["Walk after lunch"])
        # stamped in another offset: 09:10 at -06:00 is 15:10 UTC, after 09:20 at -05:00 (14:20 UTC)
        self.assertEqual(self.accept(home, b, "2026-10-30T09:10:00-06:00", "Walk at noon"), ["Walk at noon"])
        names = sorted(os.listdir(os.path.join(home, "plans")))
        self.assertEqual(names, ["2026-10-30-2.json", "2026-10-30-3.json", "2026-10-30.json"])

    def test_across_a_daylight_saving_change(self):
        home, b = ready_home()
        self.accept(home, b, "2026-11-01T01:30:00-05:00", "Walk after dinner")
        self.assertEqual(self.accept(home, b, "2026-11-01T01:10:00-06:00", "Walk after lunch"), ["Walk after lunch"])


if __name__ == "__main__":
    unittest.main()
