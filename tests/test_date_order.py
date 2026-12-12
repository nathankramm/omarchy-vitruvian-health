"""Round 64, item 2 (R62-9 widened; the owner: "i don't like the dates = often"): a date like 03/04/2026 is a real day
both ways round, and it is read, never asked, by the first of these that says: a date in the same document that reads
only one way (14/10/2026); the order the agent saw it written in (the proposal's `date_order`); the computer's own
locale, then the person's units (US: month first). The document is asked, once, only when its own dates disagree, or
disagree with its agent. Every value is synthetic."""

import json
import os
import unittest

import helpers
from test_coach import read
from test_lab_range_data import person
from vitruvian import parse

NAMES = (
    ("ldl_c", "LDL-C", "104", "mg/dL"),
    ("hdl_c", "HDL-C", "52", "mg/dL"),
    ("triglycerides", "TRIG", "98", "mg/dL"),
)
# two real days both ways round, Mar 4 and Apr 3, both before the suite's day (Oct 30)
BOTH = "03/04/2026"
MONTH_FIRST = "10/14/2026"
DAY_FIRST = "14/10/2026"


def rows(dates):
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
        for i, ((metric, label, value, unit), date) in enumerate(zip(NAMES, dates, strict=False))
    ]


def read_doc(dates, agent=None, env=None, units="us"):
    """A typed note read by the agent: its rows on `dates`, its `date_order` when the agent said one."""
    home = person()
    out, code = helpers.run(home, "--units", units, "add-text", "Lipids from my lab", env=env)
    assert code == 0, out
    req = read(home, "request.json")
    proposal = {
        "format": 1,
        "request_id": req["request_id"],
        "document": {"sha256": req["document"]["sha256"], "kind": "lab report"},
        "rows": rows(dates),
        "notes": "",
    }
    if agent is not None:
        proposal["date_order"] = agent
    with open(os.path.join(home, "proposal.json"), "w", encoding="utf-8") as f:
        json.dump(proposal, f)
    out, code = helpers.run(home, "--units", units, "proposal-check", env=env, check=False)
    return home, req, out, code


def days(home):
    """{metric: the day it was saved on}."""
    path = os.path.join(home, "index.jsonl")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        entries = [json.loads(line) for line in f if line.strip()]
    return {e["metric"]: e["date"][:10] for e in entries if e.get("source") == "document"}


def card(home, units="us"):
    out, code = helpers.run(home, "--units", units, "card")
    assert code == 0, out
    return out


class TheDocumentsOwnDatesTest(unittest.TestCase):
    """(a) A date in the same document that reads only one way sets the order for the rest."""

    def test_a_day_first_date_reads_the_rest_day_first(self):
        # a US computer and US units: the document's own 14/10/2026 still wins
        home, _, out, code = read_doc([DAY_FIRST, BOTH])
        self.assertEqual((code, out["saved"], out["waiting"]), (0, 2, 0), out)
        self.assertEqual(days(home), {"ldl_c": "2026-10-14", "hdl_c": "2026-04-03"})

    def test_a_month_first_date_reads_the_rest_month_first(self):
        home, _, out, code = read_doc([MONTH_FIRST, BOTH], env={"LANG": "en_GB.UTF-8"}, units="metric")
        self.assertEqual((code, out["saved"], out["waiting"]), (0, 2, 0), out)
        self.assertEqual(days(home), {"ldl_c": "2026-10-14", "hdl_c": "2026-03-04"})


class TheAgentSaysTest(unittest.TestCase):
    """(b) The order the agent saw the document write its dates in, carried in the proposal."""

    def test_the_agents_order_reads_a_date_both_ways_round(self):
        home, _, out, code = read_doc([BOTH], agent="dmy")
        self.assertEqual((code, out["saved"], out["waiting"]), (0, 1, 0), out)
        self.assertEqual(days(home), {"ldl_c": "2026-04-03"})

    def test_it_agrees_with_the_documents_own(self):
        home, _, out, code = read_doc([MONTH_FIRST, BOTH], agent="mdy", env={"LANG": "en_GB.UTF-8"})
        self.assertEqual((code, out["saved"], out["waiting"]), (0, 2, 0), out)

    def test_anything_else_is_a_format_error(self):
        _, _, out, code = read_doc([BOTH], agent="ymd")
        self.assertNotEqual(code, 0, out)
        self.assertIn('date_order must be "mdy" or "dmy"', " ".join(out["errors"]))

    def test_the_skill_asks_for_it(self):
        skill_md = os.path.join(helpers.REPO, "agents", "skills", "vitruvian-intake", "SKILL.md")
        with open(skill_md, encoding="utf-8") as f:
            skill = f.read()
        self.assertIn("`date_order`", skill)


class TheComputerSaysTest(unittest.TestCase):
    """(c) The computer's own locale, kept when Add starts, then the person's units."""

    def test_a_british_locale_reads_day_first_whatever_units_say(self):
        for key in ("LC_TIME", "LANG"):
            with self.subTest(key=key):
                home, req, out, code = read_doc([BOTH], env={key: "en_GB.UTF-8"}, units="us")
                self.assertEqual(req.get("date_order"), "dmy")
                self.assertEqual((code, out["saved"], out["waiting"]), (0, 1, 0), out)
                self.assertEqual(days(home), {"ldl_c": "2026-04-03"})

    def test_a_us_locale_reads_month_first(self):
        home, req, out, code = read_doc([BOTH], env={"LANG": "en_US.UTF-8"}, units="metric")
        self.assertEqual(req.get("date_order"), "mdy")
        self.assertEqual(days(home), {"ldl_c": "2026-03-04"})

    def test_lc_time_comes_before_lang(self):
        home, req, _, _ = read_doc([BOTH], env={"LANG": "en_US.UTF-8", "LC_TIME": "de_DE.UTF-8"})
        self.assertEqual(req.get("date_order"), "dmy")
        self.assertEqual(days(home), {"ldl_c": "2026-04-03"})

    def test_a_locale_with_no_country_leaves_it_to_units(self):
        for units, day in (("us", "2026-03-04"), ("metric", "2026-04-03")):
            with self.subTest(units=units):
                home, req, out, code = read_doc([BOTH], env={"LANG": "C.UTF-8"}, units=units)
                self.assertEqual(req.get("date_order"), "")
                self.assertEqual((code, out["saved"]), (0, 1), out)
                self.assertEqual(days(home), {"ldl_c": day})

    def test_it_never_reads_a_date_only_one_way_round(self):
        # a computer's order is a fallback: 14/10/2026 is Oct 14 on a US computer, never refused
        home, _, out, code = read_doc([DAY_FIRST], env={"LANG": "en_US.UTF-8"})
        self.assertEqual((code, out["saved"]), (0, 1), out)
        self.assertEqual(days(home), {"ldl_c": "2026-10-14"})

    def test_it_never_reads_a_day_still_to_come(self):
        # Nov 5 is after the suite's day, so 11/05/2026 is May 11 even on a US computer: its order is only a fallback
        home, _, out, code = read_doc(["11/05/2026"], env={"LANG": "en_US.UTF-8"})
        self.assertEqual((code, out.get("saved")), (0, 1), out)
        self.assertEqual(days(home), {"ldl_c": "2026-05-11"})


class WhenTheyDisagreeTest(unittest.TestCase):
    """Asked only when the document's own dates disagree, or disagree with its agent: once, on its Records line."""

    def test_the_agent_against_the_document_asks_once(self):
        home, rid, out, code = read_doc([MONTH_FIRST, BOTH, BOTH], agent="dmy")
        self.assertEqual((code, out["saved"], out["waiting"]), (0, 1, 2), out)
        held = card(home)["held"]
        self.assertEqual(held["date_ask"]["text"], f"This document writes dates like {BOTH}. Which is it?")
        self.assertEqual([r["status_text"] for r in held["rows"]], [parse.DAY_MONTH_UNCLEAR] * 2)
        self.assertTrue(all(r["date_waits"] for r in held["rows"]))

    def test_the_documents_own_dates_against_each_other_ask(self):
        home, _, out, code = read_doc([MONTH_FIRST, DAY_FIRST, BOTH])
        self.assertEqual((code, out["saved"], out["waiting"]), (0, 2, 1), out)
        self.assertIsNotNone(card(home)["held"]["date_ask"])

    def test_the_answer_reads_every_row_that_waited(self):
        home, req, _, _ = read_doc([MONTH_FIRST, BOTH, BOTH], agent="dmy")
        out, code = helpers.run(home, "--units", "us", "date-order", req["request_id"], "dmy")
        self.assertEqual((code, out["ready"]), (0, [2, 3]), out)
        out, code = helpers.run(home, "--units", "us", "approve", req["request_id"], "2", "3", "--via", "window")
        self.assertEqual(code, 0, out)
        self.assertEqual(days(home), {"ldl_c": "2026-10-14", "hdl_c": "2026-04-03", "triglycerides": "2026-04-03"})

    def test_the_computer_never_disagrees(self):
        # a day-first document on a US computer is no disagreement: the document says, and nothing is asked
        home, _, out, code = read_doc([DAY_FIRST, BOTH], agent="dmy", env={"LANG": "en_US.UTF-8"})
        self.assertEqual((code, out["waiting"]), (0, 0), out)
        self.assertIsNone(card(home)["held"])


FIVE = NAMES + (("total_cholesterol", "CHOL", "182", "mg/dL"), ("apob", "APOB", "88", "mg/dL"))


def line_of(home, rid):
    """The document's own Records line."""
    for group in card(home)["records"]["groups"]:
        for line in group["lines"]:
            if line.get("proposal") == rid:
                return line
    raise AssertionError(f"no Records line for {rid}")


def read_days(dates, unsure=()):
    """A document whose values are from `dates`, ISO, so no order is needed; `unsure` rows wait."""
    home = person()
    out, code = helpers.run(home, "add-text", "Lipids from my lab")
    assert code == 0, out
    req = read(home, "request.json")
    sent = [
        {
            "row": i + 1,
            "page": 1,
            "metric": metric,
            "label_as_written": label,
            "value_as_written": value,
            "unit_as_written": unit,
            "date_as_written": date,
            "lab_range_as_written": None,
            **({"unsure": True} if i + 1 in unsure else {}),
        }
        for i, ((metric, label, value, unit), date) in enumerate(zip(FIVE, dates, strict=False))
    ]
    proposal = {
        "format": 1,
        "request_id": req["request_id"],
        "document": {"sha256": req["document"]["sha256"], "kind": "lab report"},
        "rows": sent,
        "notes": "",
    }
    with open(os.path.join(home, "proposal.json"), "w", encoding="utf-8") as f:
        json.dump(proposal, f)
    out, code = helpers.run(home, "proposal-check")
    assert code == 0, out
    return home, req["request_id"]


class EveryDateShowsTest(unittest.TestCase):
    """Every saved value's date shows in Records: the line says the newest, and beneath it the others (round 64)."""

    def test_one_day_says_nothing_more(self):
        home, rid = read_days(["2026-10-14"] * 3)
        line = line_of(home, rid)
        self.assertEqual((line["date"], line["days"]), ("Oct 14", ""))

    def test_the_other_days_newest_first(self):
        home, rid = read_days(["2026-03-03", "2026-10-14", "2026-06-02"])
        line = line_of(home, rid)
        self.assertEqual((line["date"], line["days"]), ("Oct 14", "Also from Jun 2 and Mar 3"))

    def test_one_other_day(self):
        home, rid = read_days(["2026-10-14", "2026-06-02", "2026-10-14"])
        self.assertEqual(line_of(home, rid)["days"], "Also from Jun 2")

    def test_past_three_the_range_is_named(self):
        # D516: "From Jun 1 to Oct 14, 5 days" where it read "Also from Sep 1, Aug 1, Jul 1 and 1 more day"
        home, rid = read_days(["2026-10-14", "2026-09-01", "2026-08-01", "2026-07-01", "2026-06-01"])
        self.assertEqual(line_of(home, rid)["days"], "From Jun 1 to Oct 14, 5 days")

    def test_a_waiting_line_names_its_saved_values_days(self):
        # the unsure value waits and says its own date beneath; the saved ones' other day is said on the line
        home, rid = read_days(["2026-10-14", "2026-06-02", "2026-03-03"], unsure=(3,))
        line = line_of(home, rid)
        self.assertEqual(
            (line["what"], line["date"], line["days"]), ("2 saved, 1 to check", "Oct 14", "Also from Jun 2")
        )
        self.assertEqual([r["date"] for r in card(home)["held"]["rows"]], ["Mar 3"])

    def test_records_paints_it_under_the_line(self):
        with open(os.path.join(helpers.REPO, "qml", "views", "Records.qml"), encoding="utf-8") as f:
            qml = f.read()
        self.assertIn('objectName: "records-days"', qml)
        self.assertIn("text: item.modelData.days", qml)


if __name__ == "__main__":
    unittest.main()
