"""Round 42, B1, as its review reproduced it in the window with real keys and clicks: 185 kept, reopened and changed to
158, was saved unasked by Esc, a tab or a close; "91 kg" chosen, then Definitions, Back and Previous showed "91 lb", and
Esc saved 41.3 kg; the box edited to 191 after the question, the "91 kg" button saved 191 kg. Each answer now belongs to
the one reading it was given for. Offscreen, on the sample (last weight 199.8 lb), the panel in a Loader as Omarchy's
shell mounts it."""

import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

TODAY = {"VITRUVIAN_TODAY": "2026-11-26"}
WAITS = "Weight waits for you. Last reading was 199.8 lb on "

# 185 kept with its second Enter, then ‹ Previous and the number changed to 158
EDITED = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.type("185"); rig.enter(); },
        { until: function () { return rig.ci().message.indexOf("Press Enter to keep it.") >= 0; }, tries: 40 },
        function () { rig.enter(); },
        { until: function () { return rig.ci().site && rig.ci().site.id === "waist"; }, tries: 40 },
        function () { rig.click("‹ Previous", true); },
        { until: function () { return rig.ci().site && rig.ci().site.id === "weight"; }, tries: 40 },
        600,
        function () { rig.say("reopened", rig.ci().field(0).text); },
        function () { rig.key(Qt.Key_A, Qt.ControlModifier); rig.type("158"); },
        300,
        function () { rig.say("answers", rig.ci().confirmedSites().join(",")); },
"""
OPENED_AGAIN = """
        function () { rig.show(); },
        { until: function () { return panel !== null && panel.notice !== ""; }, tries: 40 },
"""
LEAVES = {
    "esc": 'function () { rig.esc(); }, 3000, function () { rig.say("notice", panel.notice); },',
    "tab": 'function () { rig.click("Health", true); }, 3000, function () { rig.say("notice", panel.notice); },',
    "close": "function () { rig.hide(); }, 2500," + OPENED_AGAIN + 'function () { rig.say("notice", panel.notice); },',
    "unload": "function () { rig.closeWindow(); }, 2500,"
    + OPENED_AGAIN
    + 'function () { rig.say("notice", panel.notice); },',
}

# "Is that 91 lb or 91 kg?": 91 kg chosen, then Definitions, Back and ‹ Previous
UNIT = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.type("91"); rig.enter(); },
        { until: function () { return rig.ci().choices.length > 0; }, tries: 40 },
        function () { rig.say("asked", rig.ci().message); rig.clickItem(rig.byName("checkin-unit-kg")); },
        { until: function () { return rig.ci().site && rig.ci().site.id === "waist"; }, tries: 40 },
        function () { rig.click("Definitions ›", true); },
        1500,
        function () { rig.click("‹ Back", true); },
        1500,
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; }, tries: 40 },
        function () { rig.click("‹ Previous", true); },
        { until: function () { return rig.ci().site && rig.ci().site.id === "weight"; }, tries: 40 },
        600,
        function () { rig.say("reopened", rig.ci().field(0).text + " " + rig.ci().unitOf(rig.ci().site)); },
"""

# the question asked about 91, then the box edited to 191: the "91 kg" button speaks of 91
UNIT_EDITED = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.type("91"); rig.enter(); },
        { until: function () { return rig.ci().choices.length > 0; }, tries: 40 },
        function () { rig.key(Qt.Key_A, Qt.ControlModifier); rig.type("191"); },
        300,
        function () {
            rig.say("buttons", rig.allNamed("checkin-unit-kg").length);
            rig.say("message", "[" + rig.ci().message + "]");
            rig.ci().choose({ "label": "91 kg", "unit": "kg", "readings": ["91"] });
        },
        1500,
        function () { rig.say("on", rig.ci().site.id); rig.esc(); },
        3000,
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class EditedAfterItsAnswerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sample("--today", "2026-11-26")

    def left(self, how):
        m = journey(self.data, "checkin", EDITED + LEAVES[how], env=TODAY)
        self.assertEqual(m["reopened"], "185")
        # the change took the answer for 185
        self.assertEqual(m["answers"], "")
        self.assertEqual(m["saved_count"], "0", m)
        notice = m["notice"].replace(" ", " ")
        self.assertTrue(notice.startswith("The check-in was not saved. " + WAITS), notice)
        self.assertTrue(notice.endswith(" Start check-in to confirm or fix it."), notice)

    def test_esc_keeps_158_waiting(self):
        self.left("esc")

    def test_a_tab_keeps_158_waiting(self):
        self.left("tab")

    def test_a_close_keeps_158_waiting(self):
        self.left("close")

    def test_the_panel_unloaded_keeps_158_waiting(self):
        self.left("unload")


# 185 kept, reopened, then typed again as 185: the edit takes the answer, though the number reads the same, and Tab
# leaves the site with nothing answered (the property test's seed 122 found the answer put back)
RETYPED = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.type("185"); rig.enter(); },
        { until: function () { return rig.ci().message.indexOf("Press Enter to keep it.") >= 0; }, tries: 40 },
        function () { rig.enter(); },
        { until: function () { return rig.ci().site && rig.ci().site.id === "waist"; }, tries: 40 },
        function () { rig.click("‹ Previous", true); },
        { until: function () { return rig.ci().site && rig.ci().site.id === "weight"; }, tries: 40 },
        600,
        function () { rig.key(Qt.Key_A, Qt.ControlModifier); rig.type("185"); },
        300,
        function () { rig.tab(); },
        1200,
        function () { rig.say("on", rig.ci().site.id); rig.say("answers", rig.ci().confirmedSites().join(",")); },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class RetypedAfterAReopenTest(unittest.TestCase):
    def test_the_answer_goes_and_a_close_keeps_185_waiting(self):
        m = journey(sample("--today", "2026-11-26"), "checkin", RETYPED + LEAVES["close"], env=TODAY)
        self.assertEqual((m["on"], m["answers"]), ("waist", ""))
        self.assertEqual(m["saved_count"], "0", m)
        self.assertIn(WAITS, m["notice"].replace("\u00a0", " "))


@unittest.skipUnless(HAS_SHELL, NEEDS)
class UnitKeptWithItsReadingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sample("--today", "2026-11-26")

    def test_the_reading_shows_in_its_own_unit_and_esc_saves_it_in_kg(self):
        m = journey(self.data, "checkin", UNIT + "function () { rig.esc(); }, 3000,", env=TODAY)
        self.assertEqual(m["asked"], "Is that 91 lb or 91 kg?")
        self.assertEqual(m["reopened"], "91 kg")
        # 91 kg, within 5% of the last 90.6 kg, needs no answer; 91 lb (41.3 kg) was saved before
        self.assertAlmostEqual(float(m["saved_weight"]), 91.0, places=3)

    def test_closing_saves_it_in_kg_too(self):
        m = journey(self.data, "checkin", UNIT + LEAVES["close"], env=TODAY)
        self.assertAlmostEqual(float(m["saved_weight"]), 91.0, places=3)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class UnitButtonSpeaksOfItsNumberTest(unittest.TestCase):
    def test_an_edit_takes_the_buttons_away_and_191_is_never_saved_in_kg(self):
        m = journey(sample("--today", "2026-11-26"), "checkin", UNIT_EDITED, env=TODAY)
        self.assertEqual(m["buttons"], "0")
        self.assertEqual(m["message"], "[]")
        # the answer for 91 kg is never one for 191: 191 lb is checked as typed (4.4% under 199.8 lb, asked nothing)
        self.assertEqual(m["on"], "waist")
        self.assertAlmostEqual(float(m["saved_weight"]), 86.64, places=1)


if __name__ == "__main__":
    unittest.main()
