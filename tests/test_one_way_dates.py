"""A slash date is read as the one real day it can be, whatever Units says, and is held only where Review asks which
(round 50, R49b-5; D12, D230). Under metric units 10/14/2026 was held with "Day and month read both ways: say which
above." and nothing was asked above it: 14 is no month, so it reads only as Oct 14. A date that is a real day both ways
round as two different days (03/04/2026) is held, never guessed from Units, and Review asks once which the document
means; the answer is saved, and the rows it readies are kept at once (round 64). Every value is synthetic."""

import datetime as dt
import json
import os
import unittest

import helpers
from test_coach import read
from test_lab_range_data import person
from test_seamless import HAS_SHELL, NEEDS, journey
from vitruvian import parse, proposal

TODAY = dt.date(2026, 10, 30)
UNITS = ("us", "metric")
# every day and month a slash date can say, the impossible ones around them, and two years
PARTS = range(0, 33)
YEARS = (2025, 2026)
# days to read them on: a year's first, a day mid-year, a year's last and the suite's own day
DAYS = (dt.date(2026, 1, 1), dt.date(2026, 6, 15), dt.date(2026, 12, 31), TODAY)


def written(a, b, y):
    return f"{a:02d}/{b:02d}/{y}"


def real_days(a, b, y, today):
    """The test's own reading: the distinct real days a slash date can be, and those not after today."""
    days = set()
    for month, day in ((a, b), (b, a)):
        try:
            days.add(dt.date(y, month, day))
        except ValueError:
            pass
    return days, {d for d in days if d <= today}


class EveryDateTest(unittest.TestCase):
    def test_held_only_where_review_asks(self):
        """For every slash date: held as both ways exactly when Review's question is asked about it."""
        for today in DAYS:
            for y in YEARS:
                for a in PARTS:
                    for b in PARTS:
                        text = written(a, b, y)
                        asked = parse.either_way(text, today) is not None
                        for units in UNITS:
                            _day, why = parse.date(text, units, today)
                            if asked != (why == parse.DAY_MONTH_UNCLEAR):
                                self.fail(f"{text} on {today} in {units}: asked {asked}, read {_day, why}")

    def test_one_real_day_reads_as_it_in_either_units(self):
        for today in DAYS:
            for y in YEARS:
                for a in PARTS:
                    for b in PARTS:
                        text = written(a, b, y)
                        days, past = real_days(a, b, y, today)
                        for units in UNITS:
                            got = parse.date(text, units, today)
                            if len(past) == 1:
                                (only,) = past
                                self.assertEqual(got, (only, None), (text, today))
                            elif len(past) == 2:
                                self.assertEqual(got, (None, parse.DAY_MONTH_UNCLEAR), (text, today))
                            elif days:
                                self.assertEqual(got[0], None, (text, today))
                                self.assertIn("future", got[1], (text, today))
                            else:
                                self.assertEqual(got, (None, parse.DATE_UNCLEAR), text)

    def test_the_cases_by_name(self):
        """14 is no month: Oct 14 under either Units. 03/04/2026 is two real days: held, never by Units."""
        for units in UNITS:
            self.assertEqual(parse.date("10/14/2026", units, TODAY), (dt.date(2026, 10, 14), None), units)
            self.assertEqual(parse.date("14/10/2026", units, TODAY), (dt.date(2026, 10, 14), None), units)
            self.assertEqual(parse.date("03/04/2026", units, TODAY), (None, parse.DAY_MONTH_UNCLEAR), units)

    def test_two_days_still_to_come_ask_nothing(self):
        """11/12/2026 on Nov 1 is Nov 12 or Dec 11, both still to come: no document is dated on either, so it is held
        as a day in the future, and no question offers two days that would each be held again."""
        today = dt.date(2026, 11, 1)
        self.assertIsNone(parse.either_way("11/12/2026", today))
        day, why = parse.date("11/12/2026", "us", today)
        self.assertIsNone(day)
        self.assertIn("future", why)


def lab_rows(date):
    names = (("ldl_c", "LDL-C", "104", "mg/dL"), ("hdl_c", "HDL-C", "52", "mg/dL"))
    return [
        {
            "row": i + 1,
            "page": 1,
            "metric": metric,
            "label_as_written": label,
            "value_as_written": value,
            "unit_as_written": unit,
            "date_as_written": date,
            "lab_range_as_written": None,
        }
        for i, (metric, label, value, unit) in enumerate(names)
    ]


def propose(home, units, date, said=None, against=None):
    """The lipid rows on `date`; `said`, the agent's `date_order`; `against`, a third row on a date that reads only the
    other way round, so the document disagrees with its agent and is asked (round 64)."""
    sent_rows = lab_rows(date)
    if against:
        sent_rows.append({**lab_rows(against)[0], "row": 3, "metric": "total_cholesterol", "label_as_written": "CHOL"})
    out, code = helpers.run(home, "--units", units, "add-text", f"Lipids from my lab, collected {date}")
    assert code == 0, out
    req = read(home, "request.json")
    sent = {
        "format": 1,
        "request_id": req["request_id"],
        "document": {"sha256": req["document"]["sha256"], "kind": "lab report"},
        "rows": sent_rows,
        "notes": "",
    }
    if said:
        sent["date_order"] = said
    with open(os.path.join(home, "proposal.json"), "w", encoding="utf-8") as f:
        json.dump(sent, f)
    out, code = helpers.run(home, "--units", units, "proposal-check")
    assert code == 0, out
    return req["request_id"], out


def saved_days(home):
    path = os.path.join(home, "index.jsonl")
    if not os.path.exists(path):
        return set()
    with open(path, encoding="utf-8") as f:
        index = [json.loads(line) for line in f if line.strip()]
    return {e["date"][:10] for e in index if e.get("metric") in ("ldl_c", "hdl_c")}


class DocumentTest(unittest.TestCase):
    def test_a_date_that_reads_one_way_is_saved_in_metric(self):
        """The ledger's case: a US lab report read under metric units."""
        home = person()
        _, out = propose(home, "metric", "10/14/2026")
        self.assertEqual((out["saved"], out["waiting"]), (2, 0), out)
        self.assertEqual(saved_days(home), {"2026-10-14"})

    def test_a_date_that_reads_one_way_is_saved_in_us(self):
        home = person()
        _, out = propose(home, "us", "14/10/2026")
        self.assertEqual((out["saved"], out["waiting"]), (2, 0), out)
        self.assertEqual(saved_days(home), {"2026-10-14"})

    def test_a_date_both_ways_asks_and_the_answer_saves(self):
        """Asked when the document disagrees with its agent (round 64): its 10/14/2026 can only be month first."""
        for units, order, day in (("metric", "dmy", "2026-04-03"), ("us", "mdy", "2026-03-04")):
            with self.subTest(units=units):
                home = person()
                rid, out = propose(home, units, "03/04/2026", said="dmy", against="10/14/2026")
                self.assertEqual((out["saved"], out["waiting"]), (1, 2), out)
                review = helpers.run(home, "--units", units, "card")[0]["held"]
                self.assertEqual(review["date_ask"]["text"], "This document writes dates like 03/04/2026. Which is it?")
                for row in review["rows"]:
                    self.assertEqual(row["status_text"], parse.DAY_MONTH_UNCLEAR)
                out, code = helpers.run(home, "--units", units, "date-order", rid, order)
                self.assertEqual((code, out["ready"]), (0, [1, 2]), out)
                self.assertEqual(read(home, "fixes.json")[rid][proposal.DATE_ORDER], order)
                out, code = helpers.run(home, "--units", units, "approve", rid, "1", "2", "--via", "window")
                self.assertEqual(code, 0, out)
                self.assertEqual(saved_days(home), {day})

    def test_a_held_date_is_always_asked_above_it(self):
        """No row says "say which above" with nothing above it, in either Units, for a date like each case."""
        for units, said in ((u, s) for u in UNITS for s in (None, "dmy")):
            for date in ("10/14/2026", "14/10/2026", "03/04/2026", "05/05/2026", "11/12/2026"):
                with self.subTest(units=units, date=date, said=said):
                    home = person()
                    propose(home, units, date, said, "10/14/2026" if said else None)
                    review = helpers.run(home, "--units", units, "card")[0].get("held") or {}
                    held = [r for r in review.get("rows") or [] if r["status_text"] == parse.DAY_MONTH_UNCLEAR]
                    if held:
                        self.assertIsNotNone(review.get("date_ask"), (units, date))


STEPS = """
        { until: function () { return rig.byName("date-dmy") !== null && rig.shownChain(rig.byName("date-dmy")); } },
        function () { rig.say("asked", rig.byName("date-ask").visible); rig.clickItem(rig.byName("date-dmy")); },
        3000,
        function () { rig.click("Health", true); }, 1500,
        function () { rig.say("dates", rig.texts().indexOf("Apr 3") >= 0); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class WindowTest(unittest.TestCase):
    def test_the_window_asks_and_saves_the_answer(self):
        """The real window: the question shows on the document's Records line, and a click on Apr 3 saves the answer
        and keeps both rows (round 64). Its agent said month first; its 14/10/2026 can only be day first."""
        home = person()
        propose(home, "us", "03/04/2026", said="mdy", against="14/10/2026")
        m = journey(home, "records", STEPS)
        self.assertEqual(m.get("asked"), "true", m)
        self.assertEqual(m.get("saved_count"), "2", m)
        self.assertEqual(m.get("dates"), "true", m)


if __name__ == "__main__":
    unittest.main()
