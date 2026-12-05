"""Round 58 (D479): Review sends one engine run per press. A fast double-click on Confirm, Confirm all, "This is RMSSD"
or Done, Enter pressed twice in a Fix box, or a date's way round clicked twice, sent the engine the same step twice. The
engine's lock took them one at a time, so a value was never saved twice, but the second answered a Review the first had
closed: on v0.1.5's engine Records then said "Saved 0 values to your record." for the value just saved, and a held
day's "This is RMSSD" flashed "Nothing is waiting in Review." Now Review waits for each run's answer before it takes
another press. Offscreen, through tools/journey-bench.sh with real clicks and keys; the bench counts the verbs the
window started. Every value is synthetic."""

import unittest

import test_hrv_held
from test_add import check, start_add, write_proposal
from test_dates_either_way import propose, rows
from test_intake_rewrite import REWRITTEN, saved_then
from test_lab_range_data import person
from test_seamless import HAS_SHELL, NEEDS, journey, sample
from vitruvian.verbs_add import NOT_WAITING

SAVED_ONE = "Saved 1 value to your record."

# the first row's Confirm, twice as fast as a person can; then, once it has answered, the next row's Confirm
ROW = """
        { wait: "Review:" },
        function () {
            rig.say("rows_before", rig.view().review.rows.length);
            rig.doubleClick(rig.byText("Confirm", true));
        },
        3000,
        function () {
            rig.say("after_double", rig.verbs("approve"));
            rig.say("rows_after", rig.view().review.rows.length);
        },
        function () { rig.clickItem(rig.byText("Confirm", true)); },
        3000,
        function () {
            rig.say("after_next", rig.verbs("approve"));
            rig.say("view", panel.view);
            rig.say("checks", rig.verbs("proposal-check"));
        },
"""

ALL = """
        { wait: "Review:" },
        function () { rig.doubleClick(rig.byName("confirm-all")); },
        3000,
        function () { rig.say("approves", rig.verbs("approve")); },
"""

# Enter twice in the unit's box: the fix is checked, then saved, once
FIX = """
        { wait: "Review:" },
        function () { rig.click("Fix", true); }, 600,
        function () {
            rig.byName("fix-unit").take();
            rig.key(Qt.Key_A, Qt.ControlModifier);
            rig.type("mmol/L");
            rig.enter();
            rig.enter();
        },
        3000,
        function () { rig.say("fixes", rig.verbs("fix-row")); rig.say("approves", rig.verbs("approve")); },
"""

# a Review of one row: the double-click's first click saves it and the window goes to Records
ONE = """
        { wait: "Review:" },
        function () { rig.doubleClick(rig.byText("Confirm", true)); },
        3000,
        function () {
            rig.say("approves", rig.verbs("approve"));
            rig.say("view", panel.view);
            rig.say("result", rig.byName("records-result") ? rig.byName("records-result").children[0].text : "none");
            rig.say("texts", rig.texts());
        },
"""

RMSSD = """
        { wait: "Review:" },
        function () { rig.doubleClick(rig.byText("This is RMSSD", true)); },
        3000,
        function () { rig.say("approves", rig.verbs("approve")); },
"""

DISCARD = """
        { wait: "Review:" },
        function () { rig.clickItem(rig.byName("discard")); }, 600,
        function () { rig.doubleClick(rig.byName("discard-yes")); },
        3000,
        function () { rig.say("discards", rig.verbs("discard")); rig.say("view", panel.view); },
"""

# the agent found nothing: Done discards the empty Review
DONE = """
        { wait: "Review:" },
        function () { rig.doubleClick(rig.byText("Done", true)); },
        3000,
        function () { rig.say("discards", rig.verbs("discard")); rig.say("view", panel.view); },
"""

DATE = """
        { until: function () { return rig.byName("date-mdy") !== null && rig.shownChain(rig.byName("date-mdy")); } },
        function () { rig.doubleClick(rig.byName("date-mdy")); },
        3000,
        function () { rig.say("orders", rig.verbs("date-order")); rig.say("chosen", rig.byName("date-mdy").primary); },
"""


def clean(test, m):
    """No QML error and no binding loop in the journey's log."""
    test.assertFalse([k for k in m if k.startswith("qml_")], m)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class ConfirmTest(unittest.TestCase):
    """The sample's Review of five values, three ready to Confirm."""

    @classmethod
    def setUpClass(cls):
        cls.data = sample("--review")
        cls.row = journey(cls.data, "review", ROW)
        cls.all = journey(cls.data, "review", ALL)
        cls.fix = journey(cls.data, "review", FIX)

    def test_a_double_click_on_confirm_sends_one(self):
        self.assertEqual(self.row["after_double"], "1", self.row)
        self.assertEqual((self.row["rows_before"], self.row["rows_after"]), ("5", "4"), self.row)

    def test_the_next_confirm_works_once_the_first_has_answered(self):
        self.assertEqual(self.row["after_next"], "2", self.row)
        self.assertEqual(self.row["saved_count"], "2", self.row)
        clean(self, self.row)

    def test_the_window_never_runs_the_agents_check(self):
        """Confirm then autosave: the ready rows save themselves in the agent's proposal-check, which the window never
        starts; a Confirm beside it waits for the folder's lock (D475)."""
        self.assertEqual(self.row["checks"], "0", self.row)

    def test_a_double_click_on_confirm_all_sends_one(self):
        self.assertEqual(self.all["approves"], "1", self.all)
        self.assertEqual(self.all["saved_count"], "3", self.all)
        clean(self, self.all)

    def test_enter_twice_in_a_fix_checks_and_saves_once(self):
        self.assertEqual((self.fix["fixes"], self.fix["approves"]), ("1", "1"), self.fix)
        self.assertEqual(self.fix["saved_count"], "1", self.fix)
        self.assertIn("saved_ldl_c", self.fix)
        clean(self, self.fix)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class OneRowTest(unittest.TestCase):
    """A value the agent rewrote waits alone: the first click saves it and closes the Review."""

    @classmethod
    def setUpClass(cls):
        home, _, _ = saved_then(REWRITTEN)
        cls.m = journey(home, "review", ONE)

    def test_it_is_sent_once_and_saved_once(self):
        self.assertEqual(self.m["approves"], "1", self.m)
        self.assertEqual(self.m["saved_count"], "1", self.m)

    def test_records_says_it_was_saved_and_nothing_says_otherwise(self):
        self.assertEqual((self.m["view"], self.m["result"]), ("records", SAVED_ONE), self.m)
        self.assertNotIn(NOT_WAITING, self.m["texts"])
        clean(self, self.m)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class OtherPressesTest(unittest.TestCase):
    """This is RMSSD, Discard's Yes, Done and a date's way round each start one run, as Confirm does."""

    def test_this_is_rmssd_twice_sends_one(self):
        home, _ = test_hrv_held.the_reviews_case()
        m = journey(home, "review", RMSSD)
        self.assertEqual((m["approves"], m["saved_count"]), ("1", "1"), m)
        clean(self, m)

    def test_yes_twice_discards_once(self):
        m = journey(sample("--review"), "review", DISCARD)
        self.assertEqual((m["discards"], m["view"], m["saved_count"]), ("1", "records", "0"), m)
        clean(self, m)

    def test_done_twice_discards_once(self):
        home, rid = start_add()
        write_proposal(home, rid, [])
        out, code = check(home)
        self.assertEqual((code, out["saved"], out["waiting"]), (0, 0, 0), out)
        m = journey(home, "review", DONE)
        self.assertEqual((m["discards"], m["view"], m["saved_count"]), ("1", "records", "0"), m)
        clean(self, m)

    def test_a_way_round_clicked_twice_is_sent_once(self):
        home = person()
        propose(home, rows(3))
        m = journey(home, "review", DATE)
        self.assertEqual((m["orders"], m["chosen"], m["saved_count"]), ("1", "true", "0"), m)
        clean(self, m)


if __name__ == "__main__":
    unittest.main()
