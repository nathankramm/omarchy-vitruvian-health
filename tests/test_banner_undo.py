"""The banner's Undo asks first and is restorable like Remove (round 25, review B3): before, one click removed a lab
report's values with no question, and the line vanished with no Restore."""

import datetime
import json
import os
import unittest

from test_seamless import HAS_SHELL, NEEDS, journey, sample

PID = "01SAMPLEPROPOSAL0000000000"


def this_morning():
    """The banner's document checked today: a banner ends on its own a week on (round 72), and the sample is dated
    today."""
    return datetime.datetime.combine(datetime.date.today(), datetime.time(9)).astimezone().isoformat()


STEPS = """
        { wait: "Undo" },
        function () { rig.say("banner", panel.card.intake.text); rig.clickItem(rig.byName("banner-undo")); }, 800,
        function () {
            rig.say("asked", rig.byText(panel.card.intake.ask) !== null);
            var gone = rig.byName("records-removed");
            rig.say("removed_before", gone !== null && gone.visible);
            rig.clickItem(rig.byName("banner-yes"));
        }, 2500,
        function () {
            rig.say("removed", rig.byName("records-removed") !== null && rig.byName("records-removed").visible);
            rig.clickItem(rig.byName("records-restore"));
        }, 2500,
        function () {
            var gone = rig.byName("records-removed");
            rig.say("restored", gone === null || !gone.visible);
        },
"""


@unittest.skipUnless(HAS_SHELL, NEEDS)
class BannerUndoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = sample()
        with open(os.path.join(data, "intake.json"), "w", encoding="utf-8") as f:
            json.dump({"proposal": PID, "at": this_morning()}, f)
        cls.m = journey(data, "records", STEPS)

    def test_undo_asks_first_and_removes_nothing_yet(self):
        self.assertTrue(self.m["banner"].startswith("Added"), self.m)
        self.assertEqual(self.m["asked"], "true")
        self.assertEqual(self.m["removed_before"], "false")

    def test_yes_leaves_removed_and_restore(self):
        self.assertEqual(self.m["removed"], "true")

    def test_restore_brings_it_back(self):
        self.assertEqual(self.m["restored"], "true")


# round 33, G-8: Remove on the same document's line asks on its line, never in the banner at the top
ON_THE_LINE = """
        { wait: "Undo" },
        function () {
            var mine = function (l) { return l.modelData.proposal === "THE_PID"; };
            var line = rig.allNamed("records-line").filter(mine)[0];
            rig.clickItem(line.children.filter(function (c) { return c.objectName === "records-remove"; })[0]);
        }, 800,
        function () {
            rig.say("banner_asks", rig.byText(panel.card.intake.ask) !== null && rig.byName("banner-yes") !== null);
            rig.say("line_asks", rig.byName("records-ask") !== null);
            rig.say("undo_shown", rig.byName("banner-undo") !== null);
        },
""".replace("THE_PID", PID)


@unittest.skipUnless(HAS_SHELL, NEEDS)
class OnTheLineTest(unittest.TestCase):
    def test_remove_on_the_line_asks_on_the_line(self):
        data = sample()
        with open(os.path.join(data, "intake.json"), "w", encoding="utf-8") as f:
            json.dump({"proposal": PID, "at": this_morning()}, f)
        m = journey(data, "records", ON_THE_LINE)
        self.assertEqual((m["line_asks"], m["banner_asks"], m["undo_shown"]), ("true", "false", "true"), m)


class TheQuestionTest(unittest.TestCase):
    def test_the_card_carries_it(self):
        import helpers

        data = sample()
        with open(os.path.join(data, "intake.json"), "w", encoding="utf-8") as f:
            json.dump({"proposal": PID, "at": this_morning()}, f)
        card, _ = helpers.run(data, "card", today=datetime.date.today().isoformat())
        # "Added 1 value from …" asks "Remove 1 value?": the same count, the same word
        count = " ".join(card["intake"]["text"].split()[1:3])
        self.assertEqual(card["intake"]["ask"], f"Remove {count}?")


if __name__ == "__main__":
    unittest.main()
