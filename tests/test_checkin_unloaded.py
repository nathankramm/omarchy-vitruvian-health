"""Round 36, H1 (round 35, F-1): closing the window during a check-in saved nothing on a real Omarchy shell. Omarchy
mounts the panel in a Loader active only while it is open, so the save the closing window started was killed with it.
tools/journey-bench.sh now mounts the panel that way; each way out saves both sites entered (2 of 2), and what a close
saved, or kept, waits for the next opening. Offscreen, on the sample, with real keys and clicks."""

import json
import os
import subprocess
import unittest

import helpers
from test_seamless import HAS_SHELL, NEEDS, TWO_SITES, journey, sample

CLOSE = TWO_SITES + "function () { rig.hide(); }, 2500,"
# the compositor closes it (Super W): the window hides itself, then asks the shell
COMPOSITOR = TWO_SITES + "function () { rig.closeWindow(); }, 2500,"
ESC_THEN_CLOSE = TWO_SITES + "function () { rig.esc(); }, 150, function () { rig.hide(); }, 2500,"
TAB = TWO_SITES + 'function () { rig.click("Health", true); }, 2000, function () { rig.say("notice", panel.notice); },'
# Omarchy's shell never hides a panel on a workspace switch: the window stays loaded and the check-in waits for its
# person to come back
WORKSPACE = TWO_SITES + "3000, function () { rig.esc(); }, 2500,"
REOPENED = """
        function () { rig.show(); },
        { until: function () { return panel !== null && panel.notice !== ""; }, tries: 40 },
        function () { rig.say("notice", panel.notice); rig.say("notice_good", panel.noticeGood); },
"""
# Esc, then a tab before the typed waist's check answers (round 35, B-6)
ESC_THEN_TAB = """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.type("199.8"); rig.enter(); },
        900,
        function () { rig.type("36.3"); rig.key(Qt.Key_Right); rig.type("36.4"); rig.esc();
                      rig.click("Health", true); },
        2500,
"""


def saved(m):
    return int(m["saved_count"]), "saved_weight" in m, "saved_waist" in m


@unittest.skipUnless(HAS_SHELL, NEEDS)
class EveryWayOutTest(unittest.TestCase):
    def test_closing_the_window_saves_both(self):
        m = journey(sample(), "checkin", CLOSE + REOPENED)
        self.assertEqual(m["on"], "neck")
        self.assertEqual(saved(m), (2, True, True))
        self.assertEqual(m["notice"], "Your check-in so far is saved.")
        self.assertEqual(m["notice_good"], "true")

    def test_the_compositor_closing_it_saves_both(self):
        self.assertEqual(saved(journey(sample(), "checkin", COMPOSITOR)), (2, True, True))

    def test_esc_then_closing_at_once_saves_both(self):
        self.assertEqual(saved(journey(sample(), "checkin", ESC_THEN_CLOSE)), (2, True, True))

    def test_a_tab_saves_both_and_says_so(self):
        m = journey(sample(), "checkin", TAB)
        self.assertEqual(saved(m), (2, True, True))
        self.assertEqual(m["notice"], "Your check-in so far is saved.")

    def test_a_workspace_switch_keeps_it_for_esc(self):
        self.assertEqual(saved(journey(sample(), "checkin", WORKSPACE)), (2, True, True))

    def test_esc_then_a_tab_at_once_saves_both(self):
        self.assertEqual(saved(journey(sample(), "checkin", ESC_THEN_TAB)), (2, True, True))


def keep(data, draft_id, values):
    env = dict(os.environ, VITRUVIAN_HOME=data)
    sites = [{"id": k, "label": k.title()} for k in values]
    payload = {"id": draft_id, "draft": {"values": values, "pending": {}, "confirm": [], "sites": sites}}
    subprocess.run(
        [os.path.join(helpers.REPO, "bin", "vitruvian"), "checkin-draft", "keep", json.dumps(payload)],
        check=True,
        capture_output=True,
        env=env,
    )


@unittest.skipUnless(HAS_SHELL, NEEDS)
class OutlivesTheShellTest(unittest.TestCase):
    """R24-B6: a shell that died mid check-in (a restart) lost it. The draft on disk is left when the window next
    opens."""

    def test_a_draft_a_dead_window_kept_is_saved_on_the_next_opening(self):
        data = sample()
        keep(
            data,
            "dead-1",
            {"weight": {"readings": ["199.8"], "unit": "lb"}, "waist": {"readings": ["36.3", "36.4"], "unit": "in"}},
        )
        steps = """
        { until: function () { return panel !== null && panel.notice !== ""; }, tries: 40 },
        function () { rig.say("notice", panel.notice); },
"""
        m = journey(data, "", steps)
        self.assertEqual(saved(m), (2, True, True))
        self.assertEqual(m["notice"], "Your check-in so far is saved.")

    def test_one_a_close_could_not_save_is_there_at_start_check_in(self):
        data = sample()
        steps = (
            """
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        function () { rig.type("3"); },
        400,
        function () { rig.hide(); },
        2500,
"""
            + REOPENED
            + """
        function () { rig.say("view_after", panel.view); panel.go("checkin"); },
        { until: function () { return rig.ci() !== null && rig.ci().site !== null; } },
        600,
        function () { rig.say("kept_typed", rig.ci().field(0).text); },
"""
        )
        m = journey(data, "checkin", steps)
        self.assertEqual(m["saved_count"], "0")
        # named with why (round 40, H1)
        notice = m["notice"].replace("\u00a0", " ").replace("\u2060", "")
        self.assertTrue(notice.startswith("The check-in was not saved. Weight waits for you. Outside "), notice)
        self.assertTrue(notice.endswith("check the unit and the reading. Start check-in to confirm or fix it."), notice)
        self.assertEqual(m["kept_typed"], "3")


if __name__ == "__main__":
    unittest.main()
