"""Round 40, H4: after onboarding's Test it, every card read re-chmodded agent-test.json, the window's watch saw the
attribute change, and the engine read the card again: about once a second for as long as the shell ran, the bar's own
engine too, half a core on every laptop that pressed Test it. A file Vitruvian reads is changed only when its mode is
wrong now, so an idle window and bar read no card at all, with every state file there (the agent test, a plan, rows in
Review, a backup), each written by an agent's umask. Every record is synthetic."""

import unittest

from test_read_touches_nothing import every_state_file
from test_seamless import HAS_SHELL, NEEDS, journey

# the window's own engine, and a second one as the bar's (its own Engine, with the window closed): each one's card
# reads over a minute of nothing happening, after the start-up reads have settled
IDLE = """
        { until: function () { return panel !== null && panel.card !== null; } },
        function () {
            for (var i = 0; i < panel.data.length; i++)
                if (panel.data[i] && panel.data[i].cardRuns !== undefined) rig.memo.window = panel.data[i];
            var c = Qt.createComponent(Qt.resolvedUrl("plugin/qml/Engine.qml"));
            rig.memo.bar = c.createObject(rig, {});
            rig.say("bar_made", rig.memo.bar !== null);
        },
        { until: function () { return rig.memo.bar && rig.memo.bar.card !== null; }, tries: 100 },
        6000,
        function () { rig.memo.w0 = rig.memo.window.cardRuns; rig.memo.b0 = rig.memo.bar.cardRuns; },
        60000,
        function () {
            rig.say("window_runs", rig.memo.window.cardRuns - rig.memo.w0);
            rig.say("bar_runs", rig.memo.bar.cardRuns - rig.memo.b0);
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class IdleEngineTest(unittest.TestCase):
    def test_an_idle_window_and_bar_read_no_card_for_a_minute(self):
        m = journey(every_state_file(), "body", IDLE, env={"JOURNEY_TIMEOUT": "150"})
        self.assertEqual(m.get("bar_made"), "true", m)
        self.assertEqual((m.get("window_runs"), m.get("bar_runs")), ("0", "0"), m)


if __name__ == "__main__":
    unittest.main()
