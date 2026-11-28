"""Round 44, F7 (class of R38-B-2): a waist mistyped "19" was left waiting on Oct 15; on Nov 20 Start check-in restored
it, the person fixed it to 91 as the notice asked, and it was saved dated Nov 20, while the same reading confirmed
unchanged kept Oct 15; the screen showed no day for the restored reading. A reading carried from an earlier day keeps
that day however it is confirmed or fixed, and the window says the day beside its box. Every record is synthetic."""

import json
import os
import unittest

import helpers
from helpers import entry
from test_seamless import HAS_SHELL, NEEDS, journey, sample

SITES = [{"id": "waist", "label": "Waist", "unit": "cm", "readings": 2}]
FIXED = {"waist": {"readings": ["91", "91"], "unit": "cm"}}
TAKEN = "Taken on Oct 15: it is saved under that day."


def left_on_oct_15():
    home = helpers.new_home()
    helpers.write_index(
        home,
        [
            entry("height", 180.0, "2026-09-01", "onboarding"),
            entry("waist", 92.0, "2026-10-01"),
            entry("weight", 90.0, "2026-10-14", "quick"),
        ],
    )
    d1 = {
        "id": "D1", "values": {}, "pending": {"waist": {"readings": ["19", "19"], "unit": "cm"}}, "confirm": [],
        "sites": SITES, "index": 0, "skipped": {}, "returnTo": -1, "needThird": False, "typed": ["19", "19"],
    }  # fmt: skip
    out, code = helpers.run(home, "checkin-draft", "leave", json.dumps({"id": "D1", "draft": d1}), today="2026-10-15")
    assert code == 0 and "Waist waits for you" in out["notice"]["text"], out
    return home


def continued(home):
    """Nov 20: Start check-in continues the kept draft under a new id, as the window does."""
    card, _ = helpers.run(home, "card", today="2026-11-20")
    d2 = {**card["checkin_draft"]["draft"], "id": "D2", "pending": {}}
    out, code = helpers.run(home, "checkin-draft", "keep", json.dumps({"id": "D2", "draft": d2}), today="2026-11-20")
    assert code == 0, out
    return card


def waist_days(home):
    with open(os.path.join(home, "index.jsonl"), encoding="utf-8") as f:
        return [(e["value"], e["date"][:10]) for e in map(json.loads, f) if e["metric"] == "waist"][1:]


class AFixedReadingKeepsItsDayTest(unittest.TestCase):
    def test_the_windows_save_files_the_fix_under_oct_15(self):
        home = left_on_oct_15()
        continued(home)
        payload = {"values": FIXED, "confirm": [], "draft_id": "D2"}
        out, code = helpers.run(home, "checkin-save", json.dumps(payload), today="2026-11-20")
        self.assertEqual((code, out["saved"], out["date"]), (0, ["waist"], "2026-10-15"), out)
        self.assertEqual(waist_days(home), [(91.0, "2026-10-15")])

    def test_a_leave_files_it_there_too(self):
        home = left_on_oct_15()
        continued(home)
        d2 = {"values": FIXED, "pending": {}, "confirm": [], "sites": SITES, "index": 0, "typed": ["", ""]}
        out, code = helpers.run(
            home, "checkin-draft", "leave", json.dumps({"id": "D2", "draft": d2}), today="2026-11-20"
        )
        self.assertEqual((code, out["saved"]), (0, ["waist"]), out)
        self.assertEqual(waist_days(home), [(91.0, "2026-10-15")])

    def test_the_card_names_the_day_kept_and_continued(self):
        home = left_on_oct_15()
        card = continued(home)
        self.assertEqual(card["checkin_draft"]["taken_on"], {"waist": TAKEN})
        card, _ = helpers.run(home, "card", today="2026-11-20")
        self.assertEqual(
            (card["checkin_draft"]["state"], card["checkin_draft"]["taken_on"]), ("open", {"waist": TAKEN})
        )

    def test_a_check_in_of_today_names_no_day(self):
        home = helpers.new_home()
        helpers.write_index(home, [entry("height", 180.0, "2026-09-01", "onboarding")])
        d = {"values": FIXED, "pending": {}, "confirm": [], "sites": SITES, "index": 0, "typed": ["", ""]}
        helpers.run(home, "checkin-draft", "keep", json.dumps({"id": "T1", "draft": d}), today="2026-11-20")
        card, _ = helpers.run(home, "card", today="2026-11-20")
        self.assertEqual(card["checkin_draft"]["taken_on"], {})


# Nov 20 on the sample: a weight left at its question waits; on Nov 26 Start check-in shows it with its day
LEFT = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.type("150"); rig.enter(); },
        { until: function () { return rig.ci().message.indexOf("Press Enter to keep it.") >= 0; }, tries: 40 },
        function () { rig.esc(); }, 2500,
"""
RESTORED = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        1500,
        function () { rig.say("taken", rig.byName("checkin-taken-on").text); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class TheWindowSaysTheDayTest(unittest.TestCase):
    def test_the_restored_reading_shows_the_day_it_is_saved_under(self):
        import tempfile

        keep = os.path.join(tempfile.mkdtemp(dir=os.environ["VITRUVIAN_HOME"]), "day1")
        journey(
            sample("--today", "2026-11-20"), "checkin", LEFT, env={"VITRUVIAN_TODAY": "2026-11-20", "KEEP_WORK": keep}
        )
        m = journey(keep + ".data", "checkin", RESTORED, env={"VITRUVIAN_TODAY": "2026-11-26"})
        self.assertEqual(m["taken"], "Taken on Nov 20: it is saved under that day.")


if __name__ == "__main__":
    unittest.main()
