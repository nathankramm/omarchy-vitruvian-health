"""Round 35, G-1 (= R30-M20): with Units set to US, a lab report dated 10/05/2026 held every row ("Day and month
unclear"), 132 days of the year; each row needed Fix and a typed ISO date, and typing the date as the report prints
it, or "Oct 5 2026", held it again. Now the document is asked once which way round it writes its dates, the rows that
waited only on that are saved, and a month by name reads as itself. Round 64: asked only when the document's own dates
or its agent disagree, as here (its agent says day first, its 10/14/2026 can only be month first); otherwise read
(tests/test_date_order.py). Every value is synthetic."""

import datetime as dt
import json
import os
import subprocess
import unittest

import helpers
from test_coach import read
from test_lab_range_data import person
from test_seamless import HAS_SHELL, NEEDS, journey
from vitruvian import parse

TODAY = dt.date(2026, 11, 17)
BIN = os.path.join(helpers.ENGINE_ROOT, "bin", "vitruvian")


def rows(n, date="10/05/2026"):
    names = (
        ("ldl_c", "LDL-C", "104", "mg/dL"),
        ("hdl_c", "HDL-C", "52", "mg/dL"),
        ("triglycerides", "TRIG", "98", "mg/dL"),
    )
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
        for i, (metric, label, value, unit) in enumerate(names[:n])
    ]


def disagreeing(n):
    """`n` rows on 10/05/2026 and one on 10/14/2026, which reads only month first: with its agent's "dmy" the
    document disagrees with itself, and is asked (round 64)."""
    one_way = {
        "row": n + 1,
        "page": 1,
        "metric": "total_cholesterol",
        "label_as_written": "CHOL",
        "value_as_written": "182",
        "unit_as_written": "mg/dL",
        "date_as_written": "10/14/2026",
        "lab_range_as_written": None,
    }
    return rows(n) + [one_way]


def propose(home, row_list, said=None):
    out, code = helpers.run(home, "--units", "us", "add-text", "Lipids from my lab, collected 10/05/2026")
    assert code == 0, out
    req = read(home, "request.json")
    proposal = {
        "format": 1,
        "request_id": req["request_id"],
        "document": {"sha256": req["document"]["sha256"], "kind": "lab report"},
        "rows": row_list,
        "notes": "",
    }
    if said:
        proposal["date_order"] = said
    with open(os.path.join(home, "proposal.json"), "w", encoding="utf-8") as f:
        json.dump(proposal, f)
    out, code = helpers.run(home, "--units", "us", "proposal-check")
    return req["request_id"], out


class MonthByNameTest(unittest.TestCase):
    def test_a_month_by_name_reads_as_itself(self):
        for text in ("Nov 5 2026", "November 5, 2026", "5 Nov 2026", "05-Nov-2026", "Nov. 5, 2026"):
            for units in ("us", "metric"):
                with self.subTest(text=text, units=units):
                    self.assertEqual(parse.date(text, units, TODAY), (dt.date(2026, 11, 5), None))

    def test_a_said_order_reads_both_ways_round(self):
        self.assertEqual(parse.date("11/05/2026", "us", TODAY, "mdy")[0], dt.date(2026, 11, 5))
        self.assertEqual(parse.date("11/05/2026", "us", TODAY, "dmy")[0], dt.date(2026, 5, 11))
        self.assertEqual(parse.date("11/25/2026", "us", TODAY, "dmy"), (None, parse.DATE_UNCLEAR))

    def test_unsaid_it_is_still_held(self):
        self.assertEqual(parse.date("11/05/2026", "us", TODAY), (None, parse.DAY_MONTH_UNCLEAR))


class AskedOnceTest(unittest.TestCase):
    def setUp(self):
        self.home = person()
        self.rid, out = propose(self.home, disagreeing(3), said="dmy")
        self.assertEqual((out["saved"], out["waiting"]), (1, 3), out)

    def card(self):
        return helpers.run(self.home, "--units", "us", "card")[0]

    def test_the_document_is_asked_once(self):
        ask = self.card()["held"]["date_ask"]
        self.assertEqual(ask["text"], "This document writes dates like 10/05/2026. Which is it?")
        self.assertEqual([c["order"] for c in ask["choices"]], ["mdy", "dmy"])
        self.assertEqual([c["label"] for c in ask["choices"]], ["Oct 5, 2026", "May 10, 2026"])

    def test_the_answer_readies_every_row_it_held(self):
        out, code = helpers.run(self.home, "--units", "us", "date-order", self.rid, "mdy")
        self.assertEqual((code, out["ready"]), (0, [1, 2, 3]), out)
        # the verb saves nothing itself: the window keeps the rows it readies at once (round 64), and the question is
        # gone once no value waits on it
        held = self.card()["held"]
        self.assertIsNone(held["date_ask"])
        self.assertTrue(all(r["savable"] for r in held["rows"]))
        index = os.path.join(self.home, "index.jsonl")
        saved = ""
        if os.path.exists(index):
            with open(index, encoding="utf-8") as f:
                saved = f.read()
        self.assertNotIn("ldl_c", saved)
        out, code = helpers.run(self.home, "--units", "us", "approve", self.rid, "1", "2", "3", "--via", "window")
        self.assertEqual(code, 0, out)
        with open(os.path.join(self.home, "index.jsonl"), encoding="utf-8") as f:
            index = [json.loads(line) for line in f if line.strip()]
        days = {e["date"][:10] for e in index if e.get("metric") in ("ldl_c", "hdl_c")}
        self.assertEqual(days, {"2026-10-05"})

    def test_fix_with_the_printed_date_reads_once_answered(self):
        out, _ = helpers.run(
            self.home, "--units", "us", "fix-row", self.rid, "1", "104", "mg/dL", "--date", "10/05/2026"
        )
        self.assertEqual(out["row"]["status"], "held", out)
        out, _ = helpers.run(
            self.home, "--units", "us", "fix-row", self.rid, "1", "104", "mg/dL", "--date", "Oct 5 2026"
        )
        self.assertEqual((out["row"]["status"], out["row"]["date"]), ("ok", "2026-10-05"), out)
        helpers.run(self.home, "--units", "us", "date-order", self.rid, "dmy")
        out, _ = helpers.run(
            self.home, "--units", "us", "fix-row", self.rid, "2", "52", "mg/dL", "--date", "10/05/2026"
        )
        self.assertEqual((out["row"]["status"], out["row"]["date"]), ("ok", "2026-05-10"), out)

    def test_an_agent_cannot_answer_it(self):
        env = helpers.engine_env(self.home)
        script = '"$0" date-order "$1" mdy; rc=$?; : done; exit $rc'
        marker = "Vitruvian request 01TESTREQUEST. Read the document."
        proc = subprocess.run(["bash", "-c", script, BIN, self.rid, marker], capture_output=True, text=True, env=env)
        out = json.loads(proc.stdout)
        self.assertEqual((proc.returncode, out["ok"]), (1, False), out)
        self.assertIsNotNone(self.card()["held"]["date_ask"])

    def test_a_day_still_to_come_is_never_offered(self):
        """Round 40, M2: on Nov 20, 01/12/2026 was offered as Dec 1, 2026, and choosing it held every row with the
        question gone. A document is never dated after the day it is read, so it reads Jan 12 and asks nothing."""
        self.assertEqual(parse.either_way("01/12/2026", dt.date(2026, 11, 20)), None)
        self.assertEqual(parse.date("01/12/2026", "us", dt.date(2026, 11, 20)), (dt.date(2026, 1, 12), None))
        self.assertEqual(parse.date("01/12/2026", "metric", dt.date(2026, 11, 20)), (dt.date(2026, 1, 12), None))
        self.assertEqual(parse.date("11/05/2026", "us", dt.date(2026, 11, 20)), (None, parse.DAY_MONTH_UNCLEAR))

    def test_no_question_for_a_date_that_reads_one_way(self):
        home = person()
        _, out = propose(home, rows(1, date="09/25/2026"))
        self.assertEqual(out["saved"], 1, out)
        self.assertIsNone((helpers.run(home, "--units", "us", "card")[0].get("held") or {}).get("date_ask"))


STEPS = """
        { until: function () { return rig.byName("date-mdy") !== null && rig.shownChain(rig.byName("date-mdy")); } },
        function () { rig.say("asked", rig.byName("date-ask").visible); rig.clickItem(rig.byName("date-mdy")); },
        3000,
        function () { rig.say("view", panel.view); rig.say("waiting", panel.card.held !== null); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class WindowTest(unittest.TestCase):
    def test_one_click_answers_and_keeps_what_it_readies(self):
        """Round 64 (amends round 40, M2): the click answers, and the rows that then read right are kept at once, as
        any value that passes every check is; the document's Remove still takes them back."""
        home = person()
        propose(home, disagreeing(3), said="dmy")
        m = journey(home, "records", STEPS)
        self.assertEqual((m.get("asked"), m.get("view"), m.get("waiting")), ("true", "records", "false"), m)
        self.assertEqual(m.get("saved_count"), "3", m)


if __name__ == "__main__":
    unittest.main()
