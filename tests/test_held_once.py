"""Round 64, item 1: the values that wait, under their document's Records line, through the real window offscreen with
real clicks: ✓, ✗, a correction and View each do what they say (tests/test_held_inline.py runs the engine alone). And
round 58 (D479), on the Records line since round 64: each press on a value that waits sends one engine run. A fast
double-click on ✓, ✗, Keep all or "This is RMSSD", Enter pressed twice in the correction's boxes, or a date's way round
clicked twice, once sent the engine the same step twice, and the second answered for a document the first had closed.
Offscreen, through tools/journey-bench.sh with real clicks and keys; the bench counts the verbs the window started.
Every value is synthetic."""

import unittest

import test_hrv_held
from test_add import row
from test_dates_either_way import disagreeing, propose
from test_held_inline import ROWS, ZERO, read
from test_intake_rewrite import REWRITTEN, saved_then
from test_lab_range_data import person
from test_seamless import HAS_SHELL, NEEDS, journey
from vitruvian.verbs_add import NOT_WAITING

SAVED_ONE = "Saved 1 value to your record."
UNSURE = row(3, "triglycerides", "TRIGLYCERIDES", "88", "mg/dL", unsure=True)

# the first value's ✓, twice as fast as a person can; then, once it has answered, the next one's
KEEP = """
        { until: function () { return rig.byName("held-keep") !== null; } },
        function () {
            rig.say("rows_before", rig.view().held.rows.length);
            rig.doubleClick(rig.byName("held-keep"));
        },
        3000,
        function () {
            rig.say("after_double", rig.verbs("approve"));
            rig.say("rows_after", rig.view().held.rows.length);
        },
        function () { rig.clickItem(rig.byName("held-keep")); },
        3000,
        function () {
            rig.say("after_next", rig.verbs("approve"));
            rig.say("view", panel.view);
            rig.say("checks", rig.verbs("proposal-check"));
        },
"""

ALL = """
        { until: function () { return rig.byName("records-keep-all") !== null; } },
        function () { rig.doubleClick(rig.byName("records-keep-all")); },
        3000,
        function () { rig.say("approves", rig.verbs("approve")); rig.say("left", rig.byName("held-keep") === null); },
"""

DROP = """
        { until: function () { return rig.byName("held-drop") !== null; } },
        function () { rig.doubleClick(rig.byName("held-drop")); },
        3000,
        function () {
            rig.say("drops", rig.verbs("drop"));
            rig.say("rows", rig.view().held ? rig.view().held.rows.length : 0);
        },
"""

# Enter twice in the unit's box: the correction is checked, then kept, once
FIX = """
        { until: function () { return rig.byName("held-value") !== null; } },
        function () { rig.clickItem(rig.byName("held-value")); }, 600,
        function () {
            rig.byName("fix-value").take();
            rig.key(Qt.Key_A, Qt.ControlModifier);
            rig.type("0.4");
            rig.enter();
            rig.enter();
        },
        3000,
        function () { rig.say("fixes", rig.verbs("fix-row")); rig.say("approves", rig.verbs("approve")); },
"""

# a value that waits alone: the double-click's first click keeps it, and the line says so beside it
ONE = """
        { until: function () { return rig.byName("held-keep") !== null; } },
        function () { rig.doubleClick(rig.byName("held-keep")); },
        3000,
        function () {
            rig.say("approves", rig.verbs("approve"));
            rig.say("view", panel.view);
            rig.say("texts", rig.texts());
        },
"""

RMSSD = """
        { until: function () { return rig.byText("This is RMSSD", true) !== null; } },
        function () { rig.doubleClick(rig.byText("This is RMSSD", true)); },
        3000,
        function () { rig.say("approves", rig.verbs("approve")); },
"""

DATE = """
        { until: function () { return rig.byName("date-mdy") !== null && rig.shownChain(rig.byName("date-mdy")); } },
        function () { rig.doubleClick(rig.byName("date-mdy")); },
        3000,
        function () { rig.say("orders", rig.verbs("date-order")); rig.say("approves", rig.verbs("approve")); },
"""


def clean(test, m):
    """No QML error and no binding loop in the journey's log."""
    test.assertFalse([k for k in m if k.startswith("qml_")], m)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class KeepTest(unittest.TestCase):
    """A text PDF's two flagged values, "04" and one its agent was unsure of, under its line; three saved already."""

    @classmethod
    def setUpClass(cls):
        cls.keep = journey(read(ROWS[:2] + [UNSURE, ZERO])[0], "records", KEEP)
        cls.all = journey(read(ROWS[:2] + [UNSURE, ZERO])[0], "records", ALL)
        cls.fix = journey(read(ROWS + [ZERO])[0], "records", FIX)
        cls.drop = journey(read(ROWS[:2] + [UNSURE, ZERO])[0], "records", DROP)

    def test_a_double_click_on_keep_sends_one(self):
        self.assertEqual(self.keep["after_double"], "1", self.keep)
        self.assertEqual((self.keep["rows_before"], self.keep["rows_after"]), ("2", "1"), self.keep)

    def test_the_next_keep_works_once_the_first_has_answered(self):
        self.assertEqual(self.keep["after_next"], "2", self.keep)
        self.assertEqual(self.keep["view"], "records", self.keep)
        clean(self, self.keep)

    def test_the_window_never_runs_the_agents_check(self):
        """The values that pass save themselves in the agent's proposal-check, which the window never starts; a Keep
        beside it waits for the folder's lock (D475)."""
        self.assertEqual(self.keep["checks"], "0", self.keep)

    def test_a_double_click_on_keep_all_sends_one(self):
        self.assertEqual((self.all["approves"], self.all["left"]), ("1", "true"), self.all)
        clean(self, self.all)

    def test_a_double_click_on_drop_sends_one(self):
        self.assertEqual((self.drop["drops"], self.drop["rows"]), ("1", "1"), self.drop)
        clean(self, self.drop)

    def test_enter_twice_in_a_correction_checks_and_keeps_once(self):
        self.assertEqual((self.fix["fixes"], self.fix["approves"]), ("1", "1"), self.fix)
        clean(self, self.fix)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class OneRowTest(unittest.TestCase):
    """A value the agent rewrote waits alone: the first click keeps it."""

    @classmethod
    def setUpClass(cls):
        home, _, _ = saved_then(REWRITTEN)
        cls.m = journey(home, "records", ONE)

    def test_it_is_sent_once(self):
        self.assertEqual(self.m["approves"], "1", self.m)

    def test_records_says_it_was_saved_and_nothing_says_otherwise(self):
        self.assertEqual(self.m["view"], "records", self.m)
        self.assertIn(SAVED_ONE, self.m["texts"])
        self.assertNotIn(NOT_WAITING, self.m["texts"])
        clean(self, self.m)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class OtherPressesTest(unittest.TestCase):
    """This is RMSSD and a date's way round each start one run, as ✓ does."""

    def test_this_is_rmssd_twice_sends_one(self):
        home, _ = test_hrv_held.the_reviews_case()
        m = journey(home, "records", RMSSD)
        self.assertEqual(m["approves"], "1", m)
        clean(self, m)

    def test_a_way_round_clicked_twice_is_sent_once_and_keeps_what_it_reads(self):
        home = person()
        propose(home, disagreeing(3), said="dmy")
        m = journey(home, "records", DATE)
        self.assertEqual((m["orders"], m["approves"]), ("1", "1"), m)
        clean(self, m)


LINE_KEEP = """
        { wait: "3 saved, 1 to check" },
        function () {
            rig.say("why", rig.byName("held-why").text);
            rig.say("view_shown", rig.byName("records-view").visible);
            rig.say("tabs", rig.texts().split(" | ").filter(t => t === "Review").length);
            rig.clickItem(rig.byName("held-keep"));
        },
        { wait: "4 values" },
        function () {
            rig.say("approves", rig.verbs("approve"));
            rig.say("held", rig.byName("held-keep") === null);
            rig.say("texts", rig.texts());
        },
"""

LINE_DROP = """
        { wait: "3 saved, 1 to check" },
        function () { rig.clickItem(rig.byName("held-drop")); },
        { gone: "to check" },
        function () { rig.say("drops", rig.verbs("drop")); rig.say("texts", rig.texts()); },
"""

LINE_FIX = """
        { wait: "3 saved, 1 to check" },
        function () { rig.clickItem(rig.byName("held-value")); }, 600,
        function () {
            rig.byName("fix-value").take();
            rig.key(Qt.Key_A, Qt.ControlModifier);
            rig.type("0.4");
            rig.enter();
        },
        { wait: "4 values" },
        function () {
            rig.say("fixes", rig.verbs("fix-row"));
            rig.say("approves", rig.verbs("approve"));
            rig.say("texts", rig.texts());
        },
"""

LINE_VIEW = """
        { wait: "3 saved, 1 to check" },
        function () { rig.clickItem(rig.byName("records-view")); },
        2000,
        function () { rig.say("views", rig.verbs("view-doc")); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class OnTheLine(unittest.TestCase):
    """Through the real window, offscreen, with real clicks: ✓, ✗, a correction and View each do what they say."""

    def test_keep(self):
        home, _ = read(ROWS + [ZERO])
        m = journey(home, "records", LINE_KEEP)
        self.assertIn("decimal point may be missing", m["why"])
        self.assertEqual((m["view_shown"], m["tabs"]), ("true", "0"))
        self.assertEqual((m["approves"], m["held"]), ("1", "true"))
        self.assertIn("| 4 values |", m["texts"])

    def test_drop(self):
        home, _ = read(ROWS + [ZERO])
        m = journey(home, "records", LINE_DROP)
        self.assertEqual(m["drops"], "1")
        self.assertIn("| 3 values |", m["texts"])
        self.assertNotIn("04 mg/L", m["texts"])

    def test_correct(self):
        home, _ = read(ROWS + [ZERO])
        m = journey(home, "records", LINE_FIX)
        self.assertEqual((m["fixes"], m["approves"]), ("1", "1"))
        self.assertIn("| 4 values |", m["texts"])

    def test_view(self):
        home, _ = read(ROWS + [ZERO])
        self.assertEqual(journey(home, "records", LINE_VIEW)["views"], "1")


if __name__ == "__main__":
    unittest.main()
