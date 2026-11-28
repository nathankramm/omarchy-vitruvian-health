"""Round 37, R27-F13: while a job waited, the bar and the window each read the whole card every 2 s, half a second of
a core each time on the sample, for as long as an agent took. A job's result is a file the job writes, which the
window watches; the card is read besides every 30 s, and once a minute and a second in, for what no file says (a
terminal closed, a stopped import, the minutes shown). A file written over and over, as an import's status is, is read
at the latest 2 s after its first change. Offscreen, through the real window, on a synthetic sample."""

import os
import unittest

import helpers
import test_add
from test_seamless import HAS_SHELL, NEEDS, journey, sample

# cards read while an Add waits and nothing changes, then after a file the job writes
COUNT = """
        { wait: "Body" },
        function () {
            rig.memo.cards = 0;
            panel.cardChanged.connect(function () { rig.memo.cards += 1; });
            rig.say("waiting", panel.card.waiting.add);
        },
        9000,
        function () { rig.say("quiet", rig.memo.cards); rig.memo.cards = 0; },
        function () { rig.run(["bash", "-c", "printf '{}' > \\"$1/agent-test.json\\"", "_", rig.data()]); },
        3000,
        function () { rig.say("written", rig.memo.cards); },
"""


def waiting_sample():
    data = sample()
    test_add.start_add(data)
    return data


@unittest.skipUnless(HAS_SHELL, NEEDS)
class WatchTest(unittest.TestCase):
    def test_a_wait_reads_the_card_when_a_file_changes_not_every_2_s(self):
        m = journey(waiting_sample(), "body", COUNT)
        self.assertEqual(m["waiting"], "true")
        self.assertEqual(m["quiet"], "0")
        self.assertGreaterEqual(int(m["written"]), 1)


class EngineQmlTest(unittest.TestCase):
    def test_the_fallback_is_30_s_and_a_minute(self):
        with open(os.path.join(helpers.REPO, "qml", "Engine.qml"), encoding="utf-8") as f:
            engine = f.read()
        self.assertIn("property int slowEvery: 30 * 1000", engine)
        self.assertIn("interval: 61 * 1000", engine)
        self.assertNotIn("interval: 2000\n        repeat: true", engine)


if __name__ == "__main__":
    unittest.main()
